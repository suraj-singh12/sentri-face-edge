import { Box, Modal, Stack, Text, ThemeIcon, Title } from "@mantine/core";
import { IconPhoto } from "@tabler/icons-react";

import { formatOccurrence, mediaUrl } from "../utils.js";
import { SfTag } from "./R4Layout.jsx";
import { SafeImage } from "./Shared.jsx";

// Issue #122 A6: the photograph, its date and readable context only. Media, source, Event and
// Evidence identifiers are not shown to operators here; the Evidence and Event pages keep their
// own collapsed source references.
export function WorldMediaPreview({ item, origin, context, opened, onClose }) {
  const evidence = origin?.type === "EVIDENCE";
  return (
    <Modal opened={opened} onClose={onClose} title={`${evidence ? "Evidence" : "Event"} › Media`}
      closeButtonProps={{ "aria-label": "Close media inspection" }}
      classNames={{ inner: "world-media-modal-inner world-compact-drawer-inner", content: "world-media-modal world-compact-drawer", body: "world-media-modal-body", overlay: "world-media-modal-overlay" }}>
      {item ? (
        <Stack gap="sm">
          <SfTag className="world-media-preview-tag">Inspection only</SfTag>
          <Title order={2} size="h4">{evidence ? "Supporting photograph" : "Event photograph"}</Title>
          <Box className="world-media-preview-frame">
            <SafeImage src={item.media_reference ? mediaUrl(item.media_reference) : ""} alt={evidence ? "Supporting photograph" : "Event photograph"} fit="contain" className="world-media-preview-image" fallback={<Stack align="center" gap="xs"><ThemeIcon size={54} variant="light" color="gray"><IconPhoto size={28} /></ThemeIcon><Text size="sm" fw={700}>Media preview unavailable</Text><Text size="xs" c="dimmed">This photograph is recorded, but a preview is unavailable.</Text></Stack>} />
          </Box>
          <dl className="world-media-preview-facts">
            <PreviewRow label="Recorded" value={formatOccurrence(item)} />
            {context?.event ? <PreviewRow label="Event" value={context.event} /> : null}
            <PreviewRow label="Place" value={context?.place || "Not recorded"} />
            {context?.shows ? <PreviewRow label="Supports" value={context.shows} /> : null}
          </dl>
          <Text size="xs" c="dimmed">Viewing a photograph does not run recognition or change any record.</Text>
        </Stack>
      ) : null}
    </Modal>
  );
}

function PreviewRow({ label, value }) {
  return <><dt>{label}</dt><dd>{value}</dd></>;
}
