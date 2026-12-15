import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { useEffect, useRef, useState } from "react";
import { Alert, Box, Button, Group, Loader, ScrollArea, SegmentedControl, SimpleGrid, Stack, Text, ThemeIcon } from "@mantine/core";
import { IconPhoto } from "@tabler/icons-react";
import { SafeImage } from "../components/Shared.jsx";
import { WorldMediaPreview } from "../components/WorldMediaPreview.jsx";
import { formatOccurrence, mediaUrl } from "../utils.js";
import { evidenceFinding, evidenceLabel, evidencePeople, evidenceSourceLabel } from "../utils/operatorLanguage.js";
import { worldEvidenceMediaRequestState } from "../utils/world.js";

const EVIDENCE_COLLECTIONS = [
  { label: "Evidence detail", value: "EVIDENCE" },
  { label: "Supporting media", value: "MEDIA" },
];

export function WorldEvidenceDrilldownView({ evidence, onRefresh, onCollection, onNextPage, onValidateMediaOrigin, onOpenSavedEvent }) {
  const state = evidence.collections[evidence.collection];
  const data = state?.data;
  const detail = evidence.detail || data?.evidence?.[0] || null;
  const page = data?.pagination?.[evidence.collection];
  const [previewMedia, setPreviewMedia] = useState(null);
  const mediaPanel = useRef(null);
  const focusMediaPanel = useRef(false);
  const media = evidence.collection === "MEDIA";
  useEffect(() => {
    if (media && focusMediaPanel.current && mediaPanel.current) {
      focusMediaPanel.current = false;
      mediaPanel.current.focus();
    }
  }, [media, detail]);
  const closeMediaPreview = async () => {
    if (await onValidateMediaOrigin()) setPreviewMedia(null);
  };
  if (!detail && state?.loading) {
    return <Group role="status" gap="xs"><Loader size="sm" /><Text size="sm">Loading evidence…</Text></Group>;
  }
  if (!detail) {
    return <Alert color="red" title="Could not load evidence"><Button variant="default" size="xs" onClick={onRefresh}>Try again</Button></Alert>;
  }
  const eventReference = detail.supporting_references.find(ref =>
    (detail.evidence_type === "CO_OBSERVED" && ref.source_entity_type === "OBSERVATION")
    || (detail.evidence_type === "NOTE_REFERENCE" && ref.source_entity_type === "NOTE" && ref.event_id));
  const sourceEventId = eventReference?.source_entity_type === "OBSERVATION" ? eventReference.source_entity_id : eventReference?.event_id;
  return <Stack gap="sm" className="world-evidence-shell" data-world-level="EVIDENCE">
    <Box className="world-evidence-heading">
      <Text component="h2" className="world-relationship-title">{evidenceLabel(detail.evidence_type)}</Text>
      <Text size="xs" c="dimmed">{[formatOccurrence(detail), detail.provenance?.encounter_location, !detail.active && "Inactive record"].filter(Boolean).join(" · ")}</Text>
    </Box>
    {state?.error && !media && <Alert color="yellow" title="Could not update this evidence"><Button size="xs" variant="default" onClick={onRefresh}>Retry</Button></Alert>}
    <Group justify="space-between" align="center" wrap="nowrap" className="world-evidence-collection-bar">
      <SegmentedControl size="xs" value={evidence.collection} data={EVIDENCE_COLLECTIONS} onChange={onCollection}
        disabled={state?.loading} aria-label="World evidence collection" />
      {media && page && <Text size="xs" c="dimmed">Page {state.pageNumber} · {page.returned_count} of {page.total_count}</Text>}
    </Group>
    {media
      ? <section ref={mediaPanel} className="world-evidence-media" aria-label="Supporting photographs" tabIndex={-1}>
        <SupportingMedia evidence={detail} state={state} data={data} onPreview={setPreviewMedia} onRetry={onRefresh} />
      </section>
      : <EvidenceDetail evidence={detail} onMedia={() => {
        focusMediaPanel.current = true;
        onCollection("MEDIA");
      }} />}
    <WorldPagerControls hideWhenEmpty justify="center"
            hasPrevious={state?.pageNumber > 1} hasNext={Boolean(page?.next_cursor)}
            loading={state?.loading} onPage={onNextPage} />
    {sourceEventId && onOpenSavedEvent && <Group justify="flex-end" className="world-proof-event-action">
      <Button size="xs" variant="default" data-world-event-origin={JSON.stringify(["evidence", detail.evidence_id, sourceEventId])}
        onClick={action => onOpenSavedEvent(sourceEventId, action.currentTarget)}>Open Event</Button>
    </Group>}
    <WorldMediaPreview item={previewMedia} opened={Boolean(previewMedia)} onClose={closeMediaPreview}
      origin={{ type: "EVIDENCE", evidenceId: detail.evidence_id, eventId: previewMedia?.supporting_event_id }}
      context={{ place: detail.provenance?.encounter_location, shows: evidenceFinding(detail) }} />
  </Stack>;
}

function EvidenceDetail({ evidence, onMedia }) {
  const corrected = evidence.raw_endpoints.length !== evidence.effective_endpoints.length
    || evidence.raw_endpoints.some((id, index) => id !== evidence.effective_endpoints[index]);
  const names = (field) => evidencePeople(evidence, field).join(evidence.evidence_type === "NOTE_REFERENCE" ? " → " : " · ");
  const sourceTypes = [...new Set(evidence.supporting_references.map(ref => evidenceSourceLabel(ref.source_entity_type)))];
  const photoCount = evidence.media_summary.total_count;
  return <Stack gap="sm">
    <Box>
      <Text component="h3" size="sm" fw={600}>What the evidence shows</Text>
      <Text size="sm" mt={4}>{evidenceFinding(evidence)}</Text>
    </Box>
    <dl className="world-proof-record">
      <dt>Originally recorded people</dt><dd>{names("raw_endpoints")}</dd>
      <dt>People after corrections</dt><dd>{names("effective_endpoints")}{!corrected && <Text span size="xs" c="dimmed"> · Same people</Text>}</dd>
      <dt>Source</dt><dd>{sourceTypes.join(", ") || "Source not recorded"}</dd>
      <dt>Photographs</dt><dd>{evidence.media_summary.availability === "AVAILABLE"
        ? `${photoCount} recorded` : "Unavailable for this record"}</dd>
    </dl>
    {photoCount > 0 && <Group><Button variant="default" size="xs" leftSection={<IconPhoto size={15} />} onClick={onMedia}>View supporting media</Button></Group>}
    <details className="world-proof-facts">
      <summary>How to read this record</summary>
      <Stack gap={6} mt={8}>
        <Text size="xs">The original names remain part of the saved record. Later identity corrections determine the people shown in World today.</Text>
        <Text size="xs" c="dimmed">This record describes its source. It does not measure confidence, risk or intent.</Text>
        {evidence.explanation.limitations.filter(text => !/confidence|risk|intent/i.test(text)).map(text =>
          <Text key={text} size="xs" c="dimmed">{text}</Text>,
        )}
      </Stack>
    </details>
    <details className="world-proof-facts">
      <summary>Source record references</summary>
      <dl className="world-proof-record">
        <dt>Evidence record</dt><dd>{evidence.evidence_id}</dd>
        <dt>Created by operation</dt><dd>{evidence.provenance.created_operation_id}</dd>
        {evidence.supporting_references.map(ref => <Box component="div" display="contents" key={`${ref.source_entity_type}:${ref.source_entity_id}`}>
          <dt>{evidenceSourceLabel(ref.source_entity_type)}</dt><dd>{ref.source_entity_id}</dd>
          <dt>Evidence revision</dt><dd>{ref.evidence_revision_id}</dd>
        </Box>)}
      </dl>
    </details>
  </Stack>;
}

function SupportingMedia({ evidence, state, data, onPreview, onRetry }) {
  const request = worldEvidenceMediaRequestState({
    availability: evidence.media_summary.availability, data,
    loading: state?.loading, error: state?.error,
  });
  if (request === "EVIDENCE_MEDIA_LOADING") return <Group role="status" gap="xs"><Loader size="sm" /><Text size="sm">Loading supporting media…</Text></Group>;
  if (request === "EVIDENCE_MEDIA_REQUEST_FAILED") return <Alert color="yellow" title="Could not load supporting media">
    <Button size="xs" variant="default" onClick={onRetry}>Retry supporting media</Button>
  </Alert>;
  if (request === "EVIDENCE_MEDIA_NOT_REQUESTED") return <Button size="xs" variant="default" onClick={onRetry}>Load supporting media</Button>;
  if (request === "EVIDENCE_MEDIA_UNAVAILABLE") return <Text size="sm" c="dimmed">Supporting photographs are unavailable for this record.</Text>;
  if (request === "EVIDENCE_MEDIA_EMPTY") return <Text size="sm" c="dimmed">No supporting photographs found.</Text>;
  return <Box className="world-evidence-media-collection">
    <ScrollArea.Autosize mah={570}><SimpleGrid cols={{ base: 2, sm: 3, lg: 4 }} spacing="xs" p="xs">{data.media.map((item, index) =>
      <button key={item.media_id} type="button" className="world-evidence-media-card" onClick={() => onPreview(item)}>
        <SafeImage src={item.media_reference ? mediaUrl(item.media_reference) : ""} alt="" className="world-evidence-media-thumb"
          fallback={<ThemeIcon variant="light" color="gray"><IconPhoto size={17} /></ThemeIcon>} />
        <span className="world-row-main"><Text component="span" size="sm" fw={600}>Photograph {index + 1}</Text>
          <Text component="span" size="xs" c="dimmed">{formatOccurrence(item)}</Text></span>
      </button>)}</SimpleGrid></ScrollArea.Autosize>
  </Box>;
}
