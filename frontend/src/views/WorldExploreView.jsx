import { useEffect, useRef, useState } from "react";
import { ActionIcon, Alert, Avatar, Badge, Box, Button, Checkbox, Group, Loader, Paper, Popover, SegmentedControl, SimpleGrid, Stack, Switch, Text } from "@mantine/core";
import { IconChevronDown, IconInfoCircle, IconMinus, IconPlus, IconX } from "@tabler/icons-react";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { WorldProfileEntry } from "../components/WorldProfileEntry.jsx";
import { useWorldExplore } from "../hooks/useWorldExplore.js";
import { formatEventDate } from "../utils.js";
import { EVIDENCE_LABELS, IDENTITY_LABELS, PERSON_STATUS_LABELS, evidenceLabel } from "../utils/operatorLanguage.js";
import { EXPLORE_DEFAULT_FILTERS, relationshipVisibilityMessages, validateExploreCriteria } from "../utils/world.js";
import { WorldExploreCanvas } from "./WorldExploreCanvas.jsx";
import { WorldView } from "./WorldView.jsx";
import { WorldPortrait as ExplorePortrait } from "../components/WorldPortrait.jsx";

const DISCOVERIES = [{ value: "MOST_FREQUENTLY_SEEN", label: "Frequent" }, { value: "MULTIPLE_LOCATIONS", label: "Multiple locations" }, { value: "MOST_RECENTLY_SEEN", label: "Recently seen" }, { value: "CLUSTERS", label: "Clusters" }];
const TYPES = Object.entries(EVIDENCE_LABELS);
const sameCriteria = (a, b) => a.min_relationship_strength === b.min_relationship_strength
  && [...(a.evidence_type || [])].sort().join() === [...(b.evidence_type || [])].sort().join();

export function WorldExploreView(props) {
  const [handledProfile, setHandledProfile] = useState(null);
  const pendingProfile = props.focusRequest?.id !== handledProfile ? props.focusRequest : null;
  const model = useWorldExplore({ ...props, focusRequest: props.projectionRequest || pendingProfile });
  const { scope, controller, graph, selected, discovery } = model;
  const [draft, setDraft] = useState(() => ({ ...EXPLORE_DEFAULT_FILTERS }));
  const [validation, setValidation] = useState(null);
  const [weaker, setWeaker] = useState(true);
  const [failure, setFailure] = useState(null);
  const inspectorOpener = useRef(null);
  const sourceIntent = useRef(0);
  const closeProof = () => {
    ++sourceIntent.current;
    controller.actions.closeWorldProof();
  };
  useEffect(() => {
    ++sourceIntent.current;
    setFailure(null);
  }, [scope.data?.graph_revision, scope.data?.as_of]);
  useEffect(() => { ++sourceIntent.current; }, [props.active]);
  useEffect(() => { ++sourceIntent.current; }, [selected?.value]);
  useEffect(() => {
    if (!props.projectionRequest || !props.active || !scope.data || scope.loading) return;
    closeProof();
    model.project(props.projectionRequest, weaker);
    props.onProjectionHandled();
  }, [props.projectionRequest?.id, props.active, scope.loading, scope.data?.graph_revision]);
  const run = (fn) => (...args) => Promise.resolve(fn(...args)).catch(setFailure);
  const apply = (filters) => {
    const error = validateExploreCriteria(filters); setValidation(error);
    if (!error) { model.resetCanvas(); run(controller.actions.applyWorldScope)(filters, "SALIENCE"); }
  };
  const local = ["MOST_FREQUENTLY_SEEN", "MULTIPLE_LOCATIONS"].includes(model.collection);
  const clusters = model.collection === "CLUSTERS";
  const discoveryIsCurrent = discovery.collection === model.collection && discovery.data?.graph_revision === scope.data?.graph_revision
    && discovery.data?.as_of === scope.data?.as_of && (!local || discovery.period === model.period);
  const data = clusters ? scope.data : discoveryIsCurrent ? discovery.data : null;
  const page = data?.pagination?.[model.collection];
  const dirty = !sameCriteria(draft, scope.filters);
  const standard = weaker && sameCriteria(draft, EXPLORE_DEFAULT_FILTERS) && sameCriteria(scope.filters, EXPLORE_DEFAULT_FILTERS);
  const pageNumber = clusters ? scope.pageNumber : discovery.cursors?.length || 1;
  const turnPage = previous => {
    if (clusters) return previous ? controller.actions.previousWorldPage() : controller.actions.nextWorldPage();
    const history = discovery.cursors || [null];
    const cursors = previous ? history.slice(0, -1) : [...history, page.next_cursor];
    return model.discover(cursors.at(-1), cursors);
  };
  const items = clusters ? data?.clusters || [] : data?.discoveries || [];
  const choose = (item) => { inspectorOpener.current = document.activeElement; run(model.focus)(item, clusters ? "cluster" : "person"); };
  const inspect = (item) => {
    inspectorOpener.current = document.activeElement;
    model.setSelected(item);
  };
  const closeInspector = () => {
    model.setSelected(null);
    requestAnimationFrame(() => inspectorOpener.current?.isConnected && inspectorOpener.current.focus());
  };
  const nodeIds = new Set(graph.people.map(person => person.canonical_person_id));
  const visibleEdges = graph.relationships.filter(edge => nodeIds.has(edge.source_person_id)
    && nodeIds.has(edge.target_person_id) && (weaker || edge.qualifies_for_cluster));
  const peopleById = new Map([...(scope.data?.people || []), ...graph.people].map(person => [person.canonical_person_id, person]));
  const focusName = peopleById.get(graph.focusPersonId)?.display_name;
  const projectionTitle = focusName ? `Focused on ${focusName}` : graph.cluster && `Cluster · ${graph.cluster.member_count} people`;
  const loading = scope.loading || model.loading || discovery.loading;

  const showProof = async () => {
    if (!selected) return;
    if (selected.type === "relationship") {
      controller.actions.setWorldProofEntry({ ...selected, binding: graph.binding });
      return;
    }
    if (selected.type === "cluster") await controller.actions.openWorldCluster(selected.value);
    else await controller.actions.openWorldPerson(selected.value, graph.personPage);
  };
  const openSource = async (eventId) => {
    const intent = ++sourceIntent.current;
    if (selected.type === "relationship") {
      const revision = graph.binding.revision;
      if (await controller.actions.validateWorldRevision(revision) && intent === sourceIntent.current) {
        await props.onOpenSavedEvent(eventId, isCurrent => controller.actions.prepareWorldReturn(revision, isCurrent));
      }
      return;
    }
    const result = await controller.actions.openWorldPerson(selected.value, graph.personPage);
    if (result && intent === sourceIntent.current) await controller.actions.openWorldEvent({ event_id: eventId });
  };
  const proofProps = {};
  for (const [prop, action] of Object.entries({ onRefresh: "refreshWorld", onApplyScope: "applyWorldScope", onCollection: "selectWorldCollection", onNextPage: "nextWorldPage", onFirstPage: "firstWorldPage", onOpenCluster: "openWorldCluster", onCloseCluster: "closeWorldCluster", onRefreshCluster: "refreshWorldCluster", onClusterCollection: "selectWorldClusterCollection", onNextClusterPage: "nextWorldClusterPage", onOpenPerson: "openWorldPerson", onClosePerson: "closeWorldPerson", onRefreshPerson: "refreshWorldPerson", onPersonCollection: "selectWorldPersonCollection", onNextPersonPage: "nextWorldPersonPage", onOpenEvent: "openWorldEvent", onCloseEvent: "closeWorldEvent", onRefreshEvent: "refreshWorldEvent", onEventCollection: "selectWorldEventCollection", onNextEventPage: "nextWorldEventPage", onOpenEvidence: "openWorldEvidence", onCloseEvidence: "closeWorldEvidence", onRefreshEvidence: "refreshWorldEvidence", onEvidenceCollection: "selectWorldEvidenceCollection", onNextEvidencePage: "nextWorldEvidencePage", onValidateMediaOrigin: "validateWorldMediaOrigin" })) proofProps[prop] = run(controller.actions[action]);
  return <Box className="world-explore">
    <WorldProfileEntry diagnosticFilters={EXPLORE_DEFAULT_FILTERS} request={props.focusRequest} onHandled={setHandledProfile} active={props.active} scope={scope} apiGet={model.get} onResolved={(person, payload) => model.focus(person, "person", person, payload)} />
    {(scope.error || model.error || failure || discovery.error) && <Alert color="red" title="World request failed" withCloseButton onClose={() => setFailure(null)}>{(scope.error || model.error || failure || discovery.error).message}<Button size="xs" variant="subtle" onClick={run(controller.actions.refreshWorld)}>Reload authoritative World</Button></Alert>}
    {scope.cluster?.notice && <Alert role="status" tabIndex={-1} data-world-return-notice color="yellow">{scope.cluster.notice}</Alert>}
    <div className="world-context"><Box className="explore-panels" data-selected={Boolean(selected)}>
      <Paper className="explore-discover" aria-label="World Explore controls">
        <Box className="explore-discovery-list">
        <Group justify="space-between" gap={4}><Text component="h2" fw={650} size="sm">Discover</Text>
          {page && <Text size="xs" c="dimmed">{pageNumber === 1 && page.returned_count ? `1–${page.returned_count} of ${page.total_count}` : `Page ${pageNumber} · ${page.returned_count} of ${page.total_count}`}</Text>}
        </Group>
        <ExploreDiscoveryControls collection={model.collection} onCollection={model.setCollection} period={model.period} onPeriod={model.setPeriod} />
        <Text size="xs" c="dimmed" className="explore-discovery-context">{local ? `Last ${model.period} days${data?.discovery_context?.latest_observed_day ? ` up to ${data.discovery_context.latest_observed_day}` : ""}.` : "Period does not apply to this collection."}</Text>
        <Box className="explore-records">{items.map((item) => (
          <button type="button" key={item.cluster_id || item.canonical_person_id} className="explore-record"
            aria-pressed={Boolean(selected && (item.cluster_id ? item.cluster_id === selected.value?.cluster_id : item.canonical_person_id === selected.value?.canonical_person_id))} onClick={() => choose(item)}>
            {item.cluster_id ? <Avatar.Group spacing={6}>{item.member_preview?.slice(0, 3).map(member => <ExplorePortrait key={member.canonical_person_id} person={peopleById.get(member.canonical_person_id) || member} size={20} />)}</Avatar.Group>
              : <ExplorePortrait person={peopleById.get(item.canonical_person_id) || item} size={24} />}
            <span className="explore-record-name">{item.display_name || `Cluster ${item.ranking?.rank_position || ""} · ${item.member_count} people`}</span>
            <span className="explore-record-count">{item.count ?? item.member_count}</span>
          </button>
        ))}{!items.length && !loading && <Text size="xs" c="dimmed">No results in this collection.</Text>}</Box>
        <WorldPagerControls hideWhenEmpty hasPrevious={pageNumber > 1} hasNext={Boolean(page?.next_cursor)}
          loading={discovery.loading || scope.loading} onPage={run(turnPage)} />
        </Box>
        <Box className="explore-toolbar">
          <Group justify="space-between" gap={4}><Text component="h2" size="sm" fw={650}>Evidence shown</Text>
            {dirty && <Badge role="status" size="sm" color="yellow" variant="light">Not applied</Badge>}
            {loading && <Loader size={14} aria-label="Processing World" />}
          </Group>
          <div className="explore-criteria-row" role="group" aria-label="Minimum evidence strength">
            <Text size="xs" c="dimmed">Min. evidence strength</Text>
            <div className="explore-stepper">
              <ActionIcon variant="subtle" color="gray" size={26} aria-label="Decrease minimum evidence strength" disabled={draft.min_relationship_strength <= 1} onClick={() => setDraft({ ...draft, min_relationship_strength: draft.min_relationship_strength - 1 })}><IconMinus size={13} /></ActionIcon>
              <output aria-live="polite">{draft.min_relationship_strength}</output>
              <ActionIcon variant="subtle" color="gray" size={26} aria-label="Increase minimum evidence strength" disabled={draft.min_relationship_strength === Number.MAX_SAFE_INTEGER} onClick={() => setDraft({ ...draft, min_relationship_strength: draft.min_relationship_strength + 1 })}><IconPlus size={13} /></ActionIcon>
            </div>
          </div>
          <div className="explore-criteria-row"><Text size="xs" c="dimmed">Evidence</Text><ExploreEvidenceControl value={draft.evidence_type} onChange={(evidence_type) => setDraft({ ...draft, evidence_type })} /></div>
          <Text size="xs" c="dimmed">Applied · {(scope.filters.evidence_type || []).map(id => TYPES.find(([type]) => type === id)?.[1] || id).join(", ")} · Minimum {scope.filters.min_relationship_strength}</Text>
          <SimpleGrid cols={2} spacing={6}>
            <Button size="compact-xs" disabled={!dirty || loading} onClick={() => apply(draft)}>Apply</Button>
            <Button size="compact-xs" variant="default" disabled={standard || loading} onClick={() => { setDraft({ ...EXPLORE_DEFAULT_FILTERS }); setWeaker(true); if (!sameCriteria(scope.filters, EXPLORE_DEFAULT_FILTERS)) apply(EXPLORE_DEFAULT_FILTERS); }}>Reset</Button>
          </SimpleGrid>
          <ExploreWeakerControl value={weaker} onChange={setWeaker} />
          {validation && <Text size="xs" c="red" role="alert">{validation}</Text>}
        </Box>
      </Paper>
      <Paper className="explore-graph-panel"><WorldExploreCanvas graph={graph} selected={selected} onSelect={inspect} weaker={weaker}
        emptyLabel={scope.loading || model.loading ? "Loading graph…" : scope.data?.scope_totals?.clusters === 0 ? "No qualifying relationships in this scope." : undefined}
        hint={projectionTitle && <Group gap={6} className="explore-projection-hint"><IconInfoCircle size={15} /><Text size="xs">{projectionTitle}</Text><Button size="compact-xs" variant="default" onClick={model.resetCanvas}>Reset canvas</Button></Group>}
        summary={`${graph.people.length} people · ${visibleEdges.length} relationships`} />
        {graph.cluster && <Group className="explore-projection-status" px="xs" py={4} gap={4}><Button variant="subtle" size="compact-xs" onClick={() => inspect({ type: "cluster", value: graph.cluster })}>{graph.cluster.member_count} cluster members</Button>
        {["MEMBERS", "RELATIONSHIPS"].map(name => (
          <WorldPagerControls key={name} name={name.toLowerCase()} hideWhenEmpty loading={model.loading}
            hasPrevious={graph.cursors?.[name]?.length > 1} hasNext={Boolean(graph.pages?.[name]?.has_more)}
            onPage={run(previous => model.nextGraphPage(name, previous))} />
        ))}
        <Text size="xs" c="dimmed">{graph.pages && (graph.people.length < graph.cluster.member_count || visibleEdges.length < graph.pages.RELATIONSHIPS.total_count) && `Showing ${graph.people.length} of ${graph.cluster.member_count} members · Partial projection`}</Text></Group>}</Paper>
      {selected && <WorldExploreInspector onClose={closeInspector} onOpenProfile={id => props.onOpenProfile(id, isCurrent => controller.actions.prepareWorldReturn(graph.binding.revision, isCurrent))} selected={selected} people={graph.people} onFocus={run(() => model.focus(selected.value))} onMember={run(member => model.focus(member, "person"))} onProof={run(showProof)} onSource={run(openSource)} />}
    </Box>
    <WorldView proofOnly active={props.active} state={scope} apiGet={model.get} proofPeople={graph.people}
      onSetProofEntry={controller.actions.setWorldProofEntry}
      onOpenProfile={props.onOpenProfile} onOpenSavedEvent={props.onOpenSavedEvent} onCloseProof={closeProof}
      onValidateRevision={controller.actions.validateWorldRevision} onPrepareReturn={controller.actions.prepareWorldReturn} {...proofProps} />
    </div>
  </Box>;
}

export function ExploreEvidenceControl({ value, onChange }) {
  const [opened, setOpened] = useState(false);
  const label = value.length === 1 ? evidenceLabel(value[0]) : `${value.length} of 3 types`;
  return <Popover opened={opened} onChange={setOpened} trapFocus returnFocus position="bottom-start" width={250} shadow="md" closeOnEscape>
    <Popover.Target><Button size="compact-xs" variant="default" rightSection={<IconChevronDown size={12} />} aria-label={`Evidence · ${value.length}/3`} aria-expanded={opened} aria-haspopup="dialog" onClick={() => setOpened((current) => !current)}>{label}</Button></Popover.Target>
    <Popover.Dropdown role="dialog" aria-label="Relationship evidence selection">
      <Stack gap="sm"><Text size="xs" fw={600}>Count evidence from</Text>{TYPES.map(([type, label]) => <Checkbox key={type} size="sm" label={label} checked={value.includes(type)} disabled={value.length === 1 && value.includes(type)} onChange={(event) => onChange(event.currentTarget.checked ? [...value, type] : value.filter((item) => item !== type))} />)}<Text size="xs" c="dimmed">Selected types take effect with Apply.</Text></Stack>
    </Popover.Dropdown>
  </Popover>;
}

export function ExploreWeakerControl({ value, onChange }) {
  return <Switch size="sm" role="switch" label="Weaker links in view" aria-label="Weaker links in view" className="explore-weaker-control" checked={value}
    title="Shows relationships below the minimum strength only when both people are already visible."
    onChange={event => onChange(event.currentTarget.checked)} />;
}

export function ExploreDiscoveryControls({ collection, onCollection, period, onPeriod }) {
  const options = (items) => <Group gap={4} grow wrap="nowrap" className="explore-discovery-options" role="group" aria-label={items[0].value === "MOST_FREQUENTLY_SEEN" ? "Period-based discoveries" : "Independent discoveries"}>{items.map((item) => <Button key={item.value} size="compact-xs" variant={collection === item.value ? "light" : "default"} aria-pressed={collection === item.value} onClick={() => onCollection(item.value)}>{item.label}</Button>)}</Group>;
  return <Stack gap={8} className="explore-discovery-controls">
    <Stack gap={5}><Group justify="space-between" gap={4} wrap="nowrap"><Text size="10px" c="dimmed" fw={600}>Period-based</Text><SegmentedControl size="xs" className="explore-period" value={String(period)} onChange={(value) => onPeriod(Number(value))} data={["7", "30", "90"].map((value) => ({ value, label: `${value}d` }))} aria-label="Discovery Period in days" /></Group>{options(DISCOVERIES.slice(0, 2))}</Stack>
    <Stack gap={5} className="explore-independent-controls"><Text size="10px" c="dimmed" fw={600}>Independent of Period</Text>{options(DISCOVERIES.slice(2))}</Stack>
  </Stack>;
}

const countAvailable = (value) => Number.isSafeInteger(value) && value >= 0;

export function WorldExploreInspector({ onClose, onOpenProfile, selected, people = [], onFocus, onMember, onProof, onSource }) {
  const bodyRef = useRef(null);
  useEffect(() => { if (bodyRef.current) bodyRef.current.scrollTop = 0; }, [selected?.type, selected?.value]);
  const value = selected?.value;
  const type = selected?.type;
  const person = type === "person", cluster = type === "cluster", relationship = type === "relationship";
  const loaded = person && value.analytics_state === "LOADED";
  const nameFor = (id, fallback) => people.find((item) => item.canonical_person_id === id)?.display_name || fallback || "Name unavailable";
  const title = person ? value.display_name : cluster ? "Evidence-connected cluster" : relationship
    ? `${nameFor(value.source_person_id, value.source_display_name)} · ${nameFor(value.target_person_id, value.target_display_name)}` : "";
  const primary = person ? (loaded ? value.activity_summary?.finalized_event_count : null) : cluster ? value.member_count : value?.selected_evidence_strength;
  const primaryLabel = person ? "Events" : cluster ? "Cluster members" : "Selected evidence strength";
  const caption = person ? (loaded ? "Distinct Event appearances in the applied World scope." : "Event activity is not loaded. Focus this Person to view it.") : cluster ? "People connected by qualifying evidence under the applied criteria." : "Active records from the selected evidence types under the applied criteria.";
  const secondary = person && loaded ? [["Qualifying relationships", value.intelligence_summary?.relationship_count], ["Qualifying evidence", value.intelligence_summary?.relationship_evidence_count]] : cluster ? [["Qualifying relationships", value.evidence_basis?.relationship_count], ["Qualifying evidence", value.evidence_basis?.evidence_count]] : relationship ? [["Supporting Events", value.encounter_recurrence?.count]] : [];
  const context = person ? "Event activity and relationships are measured separately. Inspect source records and provenance in supporting proof."
    : cluster ? "Membership follows qualifying evidence under the applied criteria. Shared membership does not imply a direct relationship between every pair."
      : value?.qualifies_for_cluster ? "This direct relationship contributes to cluster membership under the applied criteria."
        : "This direct relationship is below threshold and does not contribute to cluster membership.";
  const metrics = secondary.filter(([, count]) => countAvailable(count));
  const visibilityMessages = person && loaded ? relationshipVisibilityMessages(value.intelligence_summary) : [];
  const subjectKind = person ? "Person" : cluster ? "Cluster" : "Direct relationship";
  const profileDetail = [value?.display?.rank, value?.display?.country].filter(Boolean).join(" · ");
  const endpoints = relationship ? [value.source_person_id, value.target_person_id].map(id => people.find(item => item.canonical_person_id === id)).filter(Boolean) : [];
  const sourceEvents = relationship
    ? (value.evidence_type_counts?.CO_OBSERVED ? value.encounter_recurrence?.supporting_encounters : null)
    : selected?.discovery?.supporting_encounters;
  return <Paper component="aside" aria-label="Inspector" withBorder radius="md" className="explore-inspector" data-inspector-type={type || "empty"}>
    <Group justify="space-between"><Badge size="sm" variant="default">{subjectKind}</Badge>{onClose && <ActionIcon variant="subtle" color="gray" size={26} aria-label="Close inspector" onClick={onClose}><IconX size={15} /></ActionIcon>}</Group>
    {selected && <Text component="h3" className="explore-inspector-title">{title}</Text>}
    <Box ref={bodyRef} className="explore-inspector-body">{!selected ? <Text size="sm" c="dimmed">Select a Person, cluster or direct relationship.</Text> : <Stack gap="sm">
      {person && <Group wrap="nowrap" gap="sm"><ExplorePortrait person={value} size={40} /><Box>
        <Group gap={4}><Badge size="sm" variant="default">{PERSON_STATUS_LABELS[value.lifecycle_state] || "Status unavailable"}</Badge><Badge size="sm" variant="default">{IDENTITY_LABELS[value.identity_state] || "Identity unknown"}</Badge></Group>
        {profileDetail && <Text size="xs" c="dimmed">{profileDetail}</Text>}</Box></Group>}
      {endpoints.length > 0 && <Avatar.Group spacing={8}>{endpoints.map(endpoint => <ExplorePortrait key={endpoint.canonical_person_id} person={endpoint} size={36} />)}</Avatar.Group>}
      <Paper withBorder radius="md" className="explore-inspector-finding"><Text size="xs" fw={600}>{primaryLabel}</Text><Group justify="space-between" gap="xs" mt={4}><Text className="explore-inspector-number">{countAvailable(primary) ? primary : "—"}</Text>{relationship && <Badge size="xs" variant="light" color={value.qualifies_for_cluster ? "teal" : "gray"}>{value.qualifies_for_cluster ? "Qualifies" : "Below threshold"}</Badge>}</Group><Text size="xs" c="dimmed" mt={5}>{caption}</Text></Paper>
      {metrics.length > 0 && <SimpleGrid cols={2} spacing="xs" className="explore-inspector-metrics">{metrics.map(([label, count]) => <Paper withBorder radius="md" p="xs" key={label}><Text size="md" fw={650}>{count}</Text><Text size="xs" c="dimmed">{label}</Text></Paper>)}</SimpleGrid>}
      {visibilityMessages.length > 0 && <Stack gap={2} className="explore-inspector-visibility">{visibilityMessages.map((message) => <Text size="xs" c="dimmed" key={message}>{message}</Text>)}</Stack>}
      {relationship && <InspectorSection title="Supporting evidence">{Object.entries(value.evidence_type_counts || {}).map(([kind, count]) => <Group key={kind} justify="space-between" gap="xs" wrap="nowrap" className="explore-inspector-row"><Text size="xs">{evidenceLabel(kind)}</Text><Text size="xs" fw={600}>{count}</Text></Group>)}</InspectorSection>}
      <InspectorSection title="Context"><Text size="xs" c="dimmed">{context}</Text>{relationship && <>{value.first_occurrence_at && <InspectorFact label="First recorded" value={formatEventDate(value.first_occurrence_at)} />}{value.last_occurrence_at && <InspectorFact label="Last recorded" value={formatEventDate(value.last_occurrence_at)} />}</>}</InspectorSection>
      {cluster && value.member_preview?.length > 0 && <InspectorSection title="Member preview">
        {value.member_preview.map(member => {
          const person = people.find(item => item.canonical_person_id === member.canonical_person_id) || member;
          const portrait = <ExplorePortrait person={person} size={20} />;
          return <Group key={member.canonical_person_id} gap={6} mb={4} wrap="nowrap">
            {person.allowed_actions?.includes("OPEN") && onMember
              ? <Button size="compact-xs" variant="subtle" leftSection={portrait} className="explore-inspector-source" onClick={() => onMember(person)}>{person.display_name}</Button>
              : <>{portrait}<Text size="xs">{person.display_name}</Text></>}
          </Group>;
        })}
        {(value.member_preview_state?.has_more || value.member_preview_state?.truncated) && <Text size="xs" c="dimmed">More members in supporting proof.</Text>}
      </InspectorSection>}
      {selected.discovery?.locations?.length > 0 && <InspectorSection title="Recorded locations"><Group gap={4}>{selected.discovery.locations.map((place) => <Badge key={place} size="xs" variant="outline">{place}</Badge>)}</Group></InspectorSection>}
      {sourceEvents?.length > 0 && <InspectorSection title="Source Events"><Stack gap={4}>
        {sourceEvents.slice(0, 5).map(event => <Button key={event.event_id} variant="subtle" size="compact-xs"
          className="explore-inspector-source" onClick={() => onSource(event.event_id)}>
          {[event.occasion || "Saved Event", formatEventDate(event.event_time ? event.event_time.date : event.occurred_at), event.location].filter(Boolean).join(" · ")}
        </Button>)}
        {relationship && value.encounter_recurrence.count > Math.min(5, sourceEvents.length) && <Text size="xs" c="dimmed">More results available in supporting proof.</Text>}
      </Stack></InspectorSection>}
    </Stack>}</Box>
    {selected && <Stack gap={6} className="explore-inspector-actions" data-person={person}>{person && <><Button variant="default" size="compact-xs" disabled={!value.allowed_actions?.includes("OPEN")} onClick={onFocus}>Focus Person</Button>{value.allowed_actions?.includes("OPEN") && onOpenProfile && <Button variant="default" size="compact-xs" onClick={() => onOpenProfile(value.canonical_person_id)}>Open profile</Button>}</>}<Button size="compact-xs" onClick={onProof}>Inspect supporting proof</Button></Stack>}
  </Paper>;
}

function InspectorSection({ title, children }) {
  return <Box className="explore-inspector-section"><Text size="10px" c="dimmed" fw={600} mb={5}>{title}</Text>{children}</Box>;
}
function InspectorFact({ label, value }) {
  return <Group justify="space-between" gap="xs" className="explore-inspector-row"><Text size="xs" c="dimmed">{label}</Text><Text size="xs" fw={600}>{value}</Text></Group>;
}
