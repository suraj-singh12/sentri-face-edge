import { useState } from "react";
import { Button, Group, Modal, Stack } from "@mantine/core";
import { IconAlertTriangle, IconCheck, IconCopy } from "@tabler/icons-react";
import { SfNote } from "./R4Layout.jsx";

// r4 recovery-code sheet (settings.js folderFlow / safetyGate code()). Shown once after the
// server issues a code; it cannot be dismissed by Escape or the backdrop, only acknowledged.
export function RecoveryCodeDialog({ code, title = "Save your recovery code", sharesDataDrive = false, notReady = false, acknowledgeLabel = "I saved the recovery code", onAcknowledge }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };
  return (
    <Modal
      opened={Boolean(code)}
      onClose={() => {}}
      withCloseButton={false}
      closeOnClickOutside={false}
      closeOnEscape={false}
      centered
      size={480}
      title={<span className="sf-confirm-title" data-tone="caution"><IconAlertTriangle size={20} stroke={1.6} aria-hidden="true" /><span>{title}</span></span>}
      onExitTransitionEnd={() => setCopied(false)}
    >
      <Stack gap={0}>
        <SfNote tone="warn"><b>This code is required after machine loss. </b>You cannot restore the safety copy without it. Store it in a password manager or print it, away from this computer. SentriFace will not show it again.</SfNote>
        {sharesDataDrive ? (
          <SfNote tone="warn" className="sf-gap-top"><b>This folder is on the same drive as your SentriFace data. </b>If that drive fails, the safety copy is lost too. Choose a separate or removable drive in Settings when you can.</SfNote>
        ) : null}
        {notReady ? (
          <SfNote tone="warn" className="sf-gap-top"><b>The backup drive is not ready. </b>Check that the drive is connected, then check System details.</SfNote>
        ) : null}
        <pre className="sf-code" aria-label="Recovery code">{code}</pre>
        <Group justify="space-between" wrap="wrap" gap={8}>
          <Button size="xs" variant="default" leftSection={copied ? <IconCheck size={14} /> : <IconCopy size={14} />} onClick={copy}>
            {copied ? "Recovery code copied" : "Copy recovery code"}
          </Button>
          <Button onClick={onAcknowledge}>{acknowledgeLabel}</Button>
        </Group>
      </Stack>
    </Modal>
  );
}
