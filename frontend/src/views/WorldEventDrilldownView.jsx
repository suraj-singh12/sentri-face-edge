import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { useEffect, useState } from "react";
import {
  ActionIcon,
  Alert,
  Badge,
  Box,
  Button,
  Divider,
  Group,
  Loader,
  Paper,
  ScrollArea,
  SegmentedControl,
  SimpleGrid,
  Stack,
  Text,
  ThemeIcon,
  Title,
  Tooltip,
} from "@mantine/core";
import {
  IconArrowLeft,
  IconCalendarEvent,
  IconFileDescription,
  IconFingerprint,
  IconPhoto,
  IconRefresh,
  IconRoute,
  IconUser,
} from "@tabler/icons-react";

import { SafeImage } from "../components/Shared.jsx";
import { WorldMediaPreview } from "../components/WorldMediaPreview.jsx";
import { formatEventDate, formatOccurrence, formatSavedTime, mediaUrl } from "../utils.js";
import { evidenceFinding, evidenceLabel, evidencePeople } from "../utils/operatorLanguage.js";

const EVENT_COLLECTIONS = [
  { label: "Participants", value: "PARTICIPANTS" },
  { label: "Original records", value: "PROVENANCE" },
  { label: "Evidence", value: "EVIDENCE" },
  { label: "Media", value: "MEDIA" },
];

export function WorldEventDrilldownView({ event, onBack, onRefresh, onCollection, onNextPage, onOpenEvidence, onValidateMediaOrigin, onOpenSavedEvent }) {
  const collectionState = event.collections[event.collection];
  const data = collectionState?.data;
  const summary = event.summary || data?.events?.[0] || null;
  const page = data?.pagination?.[event.collection] || null;
  const [selected, setSelected] = useState(null);
  const [previewMedia, setPreviewMedia] = useState(null);
  const closeMediaPreview = async () => {
    if (await onValidateMediaOrigin()) setPreviewMedia(null);
  };

  useEffect(() => setSelected(null), [event.collection, collectionState?.pageNumber, data?.graph_revision]);

  if (!summary && collectionState?.loading) {
    return (
      <Stack gap="sm" className="world-event-shell">
        <Button variant="subtle" size="xs" leftSection={<IconArrowLeft size={15} />} onClick={onBack} className="world-event-back">Back to scoped person</Button>
        <Stack align="center" justify="center" className="world-event-loading"><Loader color="teal" /><Text size="sm" c="dimmed">Loading the authoritative finalized event…</Text></Stack>
      </Stack>
    );
  }

  if (!summary) {
    return (
      <Stack gap="sm" className="world-event-shell">
        <Button variant="subtle" size="xs" leftSection={<IconArrowLeft size={15} />} onClick={onBack} className="world-event-back">Back to scoped person</Button>
        <Alert color="red" title="World event could not be loaded">{collectionState?.error?.message || "The required World Event contract is unavailable."}</Alert>
        <Button variant="default" size="xs" leftSection={<IconRefresh size={15} />} onClick={onRefresh}>Try again</Button>
      </Stack>
    );
  }

  return (
    <Stack gap="sm" className="world-event-shell" data-world-level="EVENT">
      <EventHeader summary={summary} binding={event.binding} state={collectionState} page={page} onBack={onBack} onRefresh={onRefresh} />
      <details className="world-proof-facts">
        <summary><Text span size="sm" fw={650}>Event fact</Text> <Text span size="xs" c="dimmed">Finalized observation and explanation</Text></summary>
        <Box mt={8}><EventExplanation summary={summary} binding={event.binding} /></Box>
      </details>
      {collectionState?.error ? <Alert color="yellow" title={`The ${event.collection.toLowerCase()} page could not be loaded`}>{collectionState.error.message}</Alert> : null}

      <Box className="world-event-workarea">
        <Box className="world-event-primary">
          <Group justify="space-between" align="center" wrap="nowrap" className="world-event-collection-bar">
            <SegmentedControl size="xs" value={event.collection} data={EVENT_COLLECTIONS} onChange={onCollection} disabled={collectionState?.loading} aria-label="World event collection" />
            <Box ta="right">
              <Text size="xs" c="dimmed">{page ? `Page ${collectionState.pageNumber} · ${page.returned_count} of ${page.total_count}` : "Bounded collection"}</Text>
              {page?.has_more ? <Text size="xs" c="dimmed">More results available</Text> : null}
            </Box>
          </Group>
          <Paper withBorder radius="md" className="world-event-collection">
            {collectionState?.loading && data ? <Box className="world-loading-stripe"><Loader size={16} /><Text size="xs">Replacing page…</Text></Box> : null}
            {collectionState?.loading && !data ? (
              <Stack align="center" justify="center" className="world-event-collection-loading"><Loader size={20} /><Text size="xs" c="dimmed">Loading authoritative {event.collection.toLowerCase()}…</Text></Stack>
            ) : <EventCollection collection={event.collection} event={data?.events?.[0]} evidence={data?.evidence || []} media={data?.media || []} page={page} selected={selected} onSelect={setSelected} />}
          </Paper>
          <WorldPagerControls hideWhenEmpty justify="center"
            hasPrevious={collectionState?.pageNumber > 1} hasNext={Boolean(page?.next_cursor)}
            loading={collectionState?.loading} onPage={onNextPage} />
        </Box>

        {selected && <Stack gap="sm" className="world-event-context">
          <Paper withBorder radius="md" className="world-event-inspector"><EventSelectionInspector item={selected} onOpenEvidence={onOpenEvidence} onPreviewMedia={setPreviewMedia} /></Paper>
        </Stack>}
      </Box>
      {onOpenSavedEvent && <Group justify="flex-end" className="world-proof-event-action"><Button size="xs" variant="default"
        data-world-event-origin={JSON.stringify(["event", summary.event_id])}
        onClick={action => onOpenSavedEvent(summary.event_id, action.currentTarget)}>Open Event</Button></Group>}
      <WorldMediaPreview item={previewMedia} opened={Boolean(previewMedia)} onClose={closeMediaPreview} origin={{ type: "EVENT", eventId: summary.event_id }}
        context={{ event: summary.context_summary?.occasion || "Saved Event", place: summary.location }} />
    </Stack>
  );
}

function EventHeader({ summary, binding, state, page, onBack, onRefresh }) {
  return (
    <Stack gap="xs">
      <Group justify="space-between" align="flex-start" wrap="nowrap" className="world-event-header">
        <Group gap="sm" wrap="nowrap" miw={0}>
          <ActionIcon variant="subtle" size={36} onClick={onBack} aria-label="Back to scoped person"><IconArrowLeft size={18} /></ActionIcon>
          <ThemeIcon size={40} radius="md" variant="light" color="teal"><IconCalendarEvent size={21} /></ThemeIcon>
          <Box miw={0}>
            <Title order={2} size="h3" fw={600}>{summary.context_summary?.occasion || "Saved Event"}</Title>
            <Text size="xs" c="dimmed" lineClamp={1}>{formatOccurrence(summary)} · {summary.location || "Location not recorded"} · {effectiveScopeLabel(binding?.filters)}</Text>
            <Text size="10px" c="dimmed" lineClamp={1}>{eventContext(summary.context_summary, summary.source)}</Text>
          </Box>
        </Group>
        <Group gap="xs" wrap="nowrap">{state?.loading ? <Loader size={17} /> : null}<Tooltip label="Refresh finalized event"><ActionIcon variant="default" size={36} onClick={onRefresh} disabled={state?.loading} aria-label="Refresh World Event"><IconRefresh size={17} /></ActionIcon></Tooltip></Group>
      </Group>
      <Group gap="xs" className="world-event-header-facts">
        <HeaderFact label="People recorded" value={summary.participant_summary.total_count} />
        <HeaderFact label="Original records" value={summary.participant_summary.provenance_total_count} />
        <HeaderFact label="Evidence" value={summary.evidence_summary.total_count} />
        <HeaderFact label="Media" value={summary.media_summary.total_count} />
        <Paper withBorder radius="sm" px="xs" py={5} className="world-event-header-fact"><Text span size="10px" c="dimmed">Finalized </Text><Text span size="xs" fw={700}>{formatSavedTime(summary.finalized_at)}</Text></Paper>
      </Group>
    </Stack>
  );
}

function HeaderFact({ label, value }) {
  return <Paper withBorder radius="sm" px="xs" py={5} className="world-event-header-fact"><Text span size="sm" fw={800}>{value}</Text><Text span size="10px" c="dimmed"> {label}</Text></Paper>;
}

function EventCollection({ collection, event, evidence, media, page, selected, onSelect }) {
  if (collection === "PARTICIPANTS") return <Participants items={event?.participants || []} page={page} selected={selected} onSelect={onSelect} />;
  if (collection === "PROVENANCE") return <Provenance items={event?.participant_provenance || []} page={page} selected={selected} onSelect={onSelect} />;
  if (collection === "EVIDENCE") return <Evidence items={evidence} page={page} selected={selected} onSelect={onSelect} />;
  return <Media items={media} page={page} selected={selected} onSelect={onSelect} />;
}

function Participants({ items, page, selected, onSelect }) {
  if (!items.length) return <EventEmpty page={page} noun="participants" />;
  return <ScrollArea.Autosize mah={535}><Stack gap={0}>{items.map((participant) => (
    <button key={participant.person_id} type="button" className="world-row world-event-participant-row" data-selected={selected?.type === "participant" && selected.value.person_id === participant.person_id} onClick={() => onSelect({ type: "participant", value: participant })}>
      <ThemeIcon size={34} radius="xl" variant="light" color="teal"><IconUser size={17} /></ThemeIcon>
      <span className="world-row-main"><Text component="span" size="sm" fw={600}>{participant.display_name || "Name unavailable"}</Text><Text component="span" size="xs" c="dimmed">Seen at this Event</Text></span>
    </button>
  ))}</Stack></ScrollArea.Autosize>;
}

function Provenance({ items, page, selected, onSelect }) {
  if (!items.length) return <EventEmpty page={page} noun="provenance records" />;
  return <ScrollArea.Autosize mah={535}><Stack gap={0}>{items.map((item, index) => (
    <button key={`${item.raw_person_id}-${index}`} type="button" className="world-row world-event-provenance-row" data-selected={selected?.type === "provenance" && selected.index === index} onClick={() => onSelect({ type: "provenance", value: item, index })}>
      <ThemeIcon size={34} variant="light" color="violet"><IconFingerprint size={17} /></ThemeIcon>
      <span className="world-row-main"><Text component="span" size="sm" fw={600}>{item.raw_display_name || "Name unavailable"} <Text span c="dimmed">→</Text> {item.effective_display_name || "Name unavailable"}</Text><Text component="span" size="xs" c="dimmed">{item.correction_operation_ids.length ? `${item.correction_operation_ids.length} recorded correction${item.correction_operation_ids.length === 1 ? "" : "s"}` : "No corrections recorded"}</Text></span>
    </button>
  ))}</Stack></ScrollArea.Autosize>;
}

function Evidence({ items, page, selected, onSelect }) {
  if (!items.length) return <EventEmpty page={page} noun="evidence records" />;
  return <ScrollArea.Autosize mah={535}><Stack gap={0}>{items.map((item) => (
    <button key={item.evidence_id} type="button" className="world-row world-event-evidence-row" data-selected={selected?.type === "evidence" && selected.value.evidence_id === item.evidence_id} onClick={() => onSelect({ type: "evidence", value: item })}>
      <ThemeIcon size={34} variant="light" color="blue"><IconFileDescription size={17} /></ThemeIcon>
      <span className="world-row-main"><Text component="span" size="sm" fw={600}>{evidenceLabel(item.evidence_type)}</Text><Text component="span" size="xs" c="dimmed">{evidenceFinding(item)}</Text></span>
      <Text component="span" size="xs" c="dimmed">{formatOccurrence(item)}</Text>
    </button>
  ))}</Stack></ScrollArea.Autosize>;
}

function Media({ items, page, selected, onSelect }) {
  if (!items.length) return <EventEmpty page={page} noun="media references" />;
  return <ScrollArea.Autosize mah={535}><SimpleGrid cols={{ base: 2, sm: 3, lg: 4 }} spacing="xs" p="xs">{items.map((item, index) => (
    <button key={item.media_id} type="button" className="world-event-media-card" data-selected={selected?.type === "media" && selected.value.media_id === item.media_id} onClick={() => onSelect({ type: "media", value: item })}>
      <SafeImage src={item.media_reference ? mediaUrl(item.media_reference) : ""} alt="" className="world-event-media-thumb" fallback={<ThemeIcon size={42} variant="light" color="gray"><IconPhoto size={21} /></ThemeIcon>} />
      <span className="world-row-main"><Text component="span" size="xs" fw={800}>Photograph {index + 1}</Text><Text component="span" size="xs" c="dimmed">{formatOccurrence(item)}</Text></span>
    </button>
  ))}</SimpleGrid></ScrollArea.Autosize>;
}

function EventEmpty({ page, noun }) {
  const complete = page && !page.has_more && page.total_count === 0;
  return <Stack gap={2} align="center" ta="center" p="lg"><Text size="sm" fw={700}>{complete ? `No ${noun} for this finalized event` : `No ${noun} returned on this page`}</Text><Text size="xs" c="dimmed">{page ? `${page.returned_count} returned of ${page.total_count} authoritative ${noun}.` : "Page state is unavailable."}</Text></Stack>;
}

function EventExplanation({ summary, binding }) {
  const explanation = summary.explanation;
  return (
    <Stack gap="sm" p="sm"><Box><Text fw={800}>Event fact</Text><Text size="10px" c="dimmed">Finalized observation and backend explanation</Text></Box><Text size="sm">{explanation.summary}</Text><Divider /><InspectorRow label="Event ID" value={summary.event_id} /><InspectorRow label="Observed" value={formatOccurrence(summary)} /><InspectorRow label="Location" value={summary.location || "Not recorded"} /><InspectorRow label="Source" value={summary.source || "Not supplied"} /><InspectorRow label="Context" value={eventContext(summary.context_summary)} /><InspectorRow label="Effective scope" value={effectiveScopeLabel(binding?.filters)} /><FactorRows factors={explanation.factual_factors} /><Box className="world-limitations"><Text size="xs" fw={700}>Limitations</Text>{explanation.limitations.map((limitation) => <Text key={limitation} size="xs" c="dimmed">{limitation}</Text>)}</Box></Stack>
  );
}

function EventSelectionInspector({ item, onOpenEvidence, onPreviewMedia }) {
  if (!item) return <Text p="sm" size="sm" c="dimmed">Select a record to see its details.</Text>;
  if (item.type === "participant") return <Stack gap="sm" p="sm"><Text fw={600}>{item.value.display_name || "Name unavailable"}</Text><Text size="sm" c="dimmed">Seen at this Event</Text></Stack>;
  if (item.type === "provenance") {
    const value = item.value;
    return <Stack gap="sm" p="sm"><Text fw={600}>Original record</Text>
      <InspectorRow label="Originally recorded person" value={value.raw_display_name || "Name unavailable"} />
      <InspectorRow label="Person after corrections" value={value.effective_display_name || "Name unavailable"} />
      <details className="world-proof-facts"><summary>Record references</summary>
        <InspectorRow label="Original record ID" value={value.raw_person_id} />
        <InspectorRow label="Current record ID" value={value.effective_person_id} />
        <InspectorRow label="Correction records" value={value.correction_operation_ids.join(", ") || "No corrections recorded"} />
      </details>
    </Stack>;
  }
  if (item.type === "media") {
    const value = item.value;
    return <Stack gap="sm" p="sm"><Text size="sm" fw={600}>Event photograph</Text><InspectorRow label="Recorded" value={formatOccurrence(value)} /><Button size="xs" variant="default" leftSection={<IconPhoto size={14} />} onClick={() => onPreviewMedia(value)}>Open photograph</Button></Stack>;
  }
  const value = item.value;
  return <Stack gap="sm" p="sm"><Text size="sm" fw={600}>{evidenceLabel(value.evidence_type)}</Text><Text size="sm">{evidenceFinding(value)}</Text>
    <InspectorRow label="Originally recorded people" value={evidencePeople(value, "raw_endpoints").join(" · ")} />
    <InspectorRow label="People after corrections" value={evidencePeople(value).join(" · ")} />
    <Button size="xs" variant="default" leftSection={<IconFileDescription size={14} />} onClick={() => onOpenEvidence(value)}>Open evidence</Button></Stack>;
}

function FactorRows({ factors }) {
  if (!factors.length) return null;
  return <Box><Text size="xs" fw={700} mb={3}>Factual factors</Text>{factors.map((factor, index) => <InspectorRow key={`${factor.factor}-${index}`} label={humanize(factor.factor)} value={formatFactorValue(factor.value)} />)}</Box>;
}

function InspectorRow({ label, value }) {
  return <Group justify="space-between" align="flex-start" gap="sm" wrap="nowrap" className="world-inspector-row"><Text size="xs" c="dimmed">{label}</Text><Text size="xs" fw={700} ta="right">{value ?? "—"}</Text></Group>;
}

function endpointLabel(values, names) {
  return values?.length ? values.map(id => names?.[id] || shortId(id)).join(" ↔ ") : "No endpoints supplied";
}

function effectiveScopeLabel(filters = {}) {
  const parts = [];
  if (filters.recent_activity) parts.push(humanize(filters.recent_activity));
  else if (filters.date_from || filters.date_to) parts.push(`${(filters.date_from ? formatEventDate(filters.date_from) : "Start")} to ${(filters.date_to ? formatEventDate(filters.date_to) : "Now")}`);
  else parts.push("All recorded time");
  if (filters.locations?.length) parts.push(filters.locations.join(", "));
  parts.push(`${humanize(filters.missing_location || "INCLUDE")} missing locations`);
  return parts.join(" · ");
}

function eventContext(context, source = null) {
  const values = [context?.occasion, context?.event_type, context?.description, source].filter(Boolean);
  return values.join(" · ") || "No context supplied";
}

function formatFactorValue(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (Array.isArray(value)) return value.map(formatFactorValue).join(", ") || "—";
  if (typeof value === "object") return Object.entries(value).map(([key, item]) => `${humanize(key)}: ${formatFactorValue(item)}`).join(" · ");
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return humanize(value);
}

function humanize(value) {
  return String(value ?? "").replace(/[_-]+/g, " ").toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase());
}

function shortId(value) {
  const text = String(value || "");
  return text.length > 18 ? `${text.slice(0, 9)}…${text.slice(-6)}` : text;
}
