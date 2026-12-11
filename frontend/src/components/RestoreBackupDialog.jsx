import { useState } from "react";
import { IconCheck } from "@tabler/icons-react";
import { ConfirmDialog } from "./ConfirmDialog.jsx";

// r4 settings.js restoreFlow(): acknowledgment sheet, then the exact RESTORE confirmation.
const restoreChecks = [
  "A safety backup of the current state is made first, so this can be reversed.",
  "The backup is checked before anything is replaced.",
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
  const made = item ? [item.detail ? `Backup made ${item.detail}` : "", item.name].filter(Boolean).join(" · ") : "";

  return (
    <ConfirmDialog
      opened={opened}
      size={finalStep ? 440 : 560}
      tone={finalStep ? "danger" : "caution"}
      icon={finalStep ? undefined : null}
      title={finalStep ? "Restore now?" : "Restore from a backup"}
      subtitle={finalStep ? undefined : made}
      message={finalStep ? "Type RESTORE to replace the current records with this backup." : undefined}
      note={finalStep ? undefined : {
        tone: "caution",
        text: <><strong>Everything recorded after this backup will be replaced. </strong>People, Events, photos, notes, connections and accounts return to how they were when the backup was made.</>,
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
        <div className="sf-restore-checks">
          <div className="sf-rows compact">
            {restoreChecks.map((check) => (
              <div key={check} className="sf-r">
                <IconCheck size={14} aria-hidden="true" className="sf-restore-check" />
                <span>{check}</span>
              </div>
            ))}
          </div>
          <label className="sf-check sf-restore-ack">
            <input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.currentTarget.checked)} />
            <span>I understand that newer records will be replaced.</span>
          </label>
        </div>
      )}
    </ConfirmDialog>
  );
}
