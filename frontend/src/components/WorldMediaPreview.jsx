import { Badge, Box, Modal, Stack, Text, ThemeIcon, Title } from "@mantine/core";
import { IconPhoto } from "@tabler/icons-react";

import { formatOccurrence, mediaUrl } from "../utils.js";
import { SafeImage } from "./Shared.jsx";

export function WorldMediaPreview({ item, origin, opened, onClose }) {
  return (
    <Modal opened={opened} onClose={onClose} title={`${origin?.type === "EVIDENCE" ? "Evidence" : "Event"} › Media`}
      closeButtonProps={{ "aria-label": "Close media inspection" }}
      classNames={{ inner: "world-media-modal-inner world-compact-drawer-inner", content: "world-media-modal world-compact-drawer", body: "world-media-modal-body", overlay: "world-media-modal-overlay" }}>
      {item ? (
        <Stack gap="sm">
          <Badge size="xs" variant="default">Inspection only</Badge>
          <Title order={2} size="h4">{originLabel(origin)}</Title>
          <Box className="world-media-preview-frame">
            <SafeImage src={item.media_reference ? mediaUrl(item.media_reference) : ""} alt={origin?.type === "EVIDENCE" ? "Supporting photograph" : "Event photograph"} fit="contain" className="world-media-preview-image" fallback={<Stack align="center" gap="xs"><ThemeIcon size={54} variant="light" color="gray"><IconPhoto size={28} /></ThemeIcon><Text size="sm" fw={700}>Media preview unavailable</Text><Text size="xs" c="dimmed">This photograph is recorded, but a preview is unavailable.</Text></Stack>} />
          </Box>
          <dl className="world-media-preview-facts">
            <PreviewRow label="Recorded" value={formatOccurrence(item)} />
          </dl>
          <details className="world-proof-facts" key={item.media_id}>
            <summary>Record references</summary>
            <dl className="world-media-preview-facts">
              <PreviewRow label="Media ID" value={item.media_id} />
              {item.source && <PreviewRow label="Source" value={item.source} />}
              {item.supporting_event_id && <PreviewRow label="Event ID" value={item.supporting_event_id} />}
              {item.supporting_evidence_id && <PreviewRow label="Evidence ID" value={item.supporting_evidence_id} />}
              <PreviewRow label="Opened from" value={originDescription(origin)} />
            </dl>
          </details>
        </Stack>
      ) : null}
    </Modal>
  );
}

function PreviewRow({ label, value }) {
  return <><dt>{label}</dt><dd>{value}</dd></>;
}

function originLabel(origin) {
  return origin?.type === "EVIDENCE" ? "Supporting photograph" : "Event photograph";
}

function originDescription(origin) {
  if (origin?.type === "EVIDENCE") return `Opened as supporting media for Evidence ${origin.evidenceId || "—"}`;
  return `Opened from Event ${origin?.eventId || "—"}`;
}
