import { useState } from "react";
import { Checkbox, Group, Stack, Text } from "@mantine/core";
import { IconCheck } from "@tabler/icons-react";
import { ConfirmDialog } from "./ConfirmDialog.jsx";

const restoreChecks = [
  "A new safety copy of the current state is made first, so this can be reversed.",
  "The copy is checked before anything is replaced.",
  "SentriFace reloads to show the restored records.",
];

export function RestoreBackupDialog({ opened, item, busy, onClose, onConfirm }) {
  const [acknowledged, setAcknowledged] = useState(false);
  const [finalStep, setFinalStep] = useState(false);

  const close = () => {
    setAcknowledged(false);
    setFinalStep(false);
    onClose();
  };

  return (
    <ConfirmDialog
      opened={opened}
      size={finalStep ? 440 : 560}
      classNames={{ overlay: "review-sheet-overlay" }}
      tone={finalStep ? "danger" : "caution"}
      title={finalStep ? "Restore now?" : "Restore from a safety copy"}
      message={finalStep ? "Replace the current records with this copy." : undefined}
      item={finalStep ? undefined : item}
      note={finalStep ? undefined : {
        tone: "caution",
        text: <><strong>Everything recorded after this copy will be replaced. </strong>People, Events, photos, notes, connections and accounts return to how they were when the copy was made.</>,
      }}
      actionLabel={finalStep ? "Restore" : "Continue…"}
      typed={finalStep ? "RESTORE" : undefined}
      confirmDisabled={!acknowledged}
      failureNote="Your current data was kept."
      busy={busy}
      onClose={close}
      onConfirm={finalStep ? onConfirm : () => setFinalStep(true)}
    >
      {!finalStep && (
        <Stack gap="sm">
          {restoreChecks.map((check) => (
            <Group key={check} gap="xs" align="flex-start" wrap="nowrap">
              <IconCheck size={16} aria-hidden="true" style={{ flexShrink: 0 }} />
              <Text size="sm">{check}</Text>
            </Group>
          ))}
          <Checkbox
            label="I understand that newer records will be replaced."
            checked={acknowledged}
            onChange={(event) => setAcknowledged(event.currentTarget.checked)}
          />
        </Stack>
      )}
    </ConfirmDialog>
  );
}
