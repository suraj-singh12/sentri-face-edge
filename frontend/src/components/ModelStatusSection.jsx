import { useRef, useState } from "react";
import { Button, Group, Modal, Text } from "@mantine/core";
import { IconAlertTriangle, IconCheck } from "@tabler/icons-react";

import { recognitionGuidance, verifiedRecognitionChange } from "../utils/recognitionCopy.js";
import { ModelSetup, useModelStatus } from "./ModelGate.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";
import { useApiClient } from "../hooks/useApiClient.js";
import { SfNote, SfSection, SfStatusLine } from "./R4Layout.jsx";

const REQUEST = { silent: true, timeoutMs: 10 * 60 * 1000 };
const UNKNOWN = "We couldn’t confirm the switch. Refresh System details before trying again.";

export function ModelStatusSection({ onChanged }) {
  const { status, refresh, error } = useModelStatus();
  const { apiPost, showToast } = useApiClient();
  const [replacing, setReplacing] = useState(false);
  const [changing, setChanging] = useState(false);
  const [rollback, setRollback] = useState(null);
  const [checking, setChecking] = useState(false);
  const [switching, setSwitching] = useState(false);
  const [notice, setNotice] = useState("");
  const rollbackButton = useRef(null);
  const refreshButton = useRef(null);

  function closeRollback() {
    setRollback(null);
    requestAnimationFrame(() => (refreshButton.current || rollbackButton.current)?.focus());
  }

  async function prepareRollback() {
    setChecking(true);
    setNotice("");
    try {
      const { preparation } = await apiPost("/api/models/rollback/prepare", {}, REQUEST);
      setRollback({ preparation, operationId: crypto.randomUUID() });
    } catch (failure) {
      setNotice(recognitionGuidance(failure.code, "We couldn’t check the previous files. Try again."));
      await refresh();
      requestAnimationFrame(() => rollbackButton.current?.focus());
    } finally {
      setChecking(false);
    }
  }

  async function executeRollback() {
    const { preparation, operationId } = rollback;
    setSwitching(true);
    try {
      const { result } = await apiPost("/api/models/rollback/execute", {
        token: preparation.token, operation_id: operationId,
        reason: "Administrator returned to the previous model files",
      }, REQUEST);
      const current = await refresh();
      if (verifiedRecognitionChange(preparation, operationId, result, current)) {
        showToast("Switched to the previous files");
      } else {
        setNotice(UNKNOWN);
      }
      onChanged?.();
    } catch (failure) {
      setNotice(failure.payload?.committed === false ? recognitionGuidance(failure.code, UNKNOWN) : UNKNOWN);
      await refresh();
    } finally {
      setSwitching(false);
      closeRollback();
    }
  }

  if (!status || error) {
    return error ? (
      <SfSection title="Face recognition">
        <SfNote tone="warn" role="alert">{notice || "Recognition status is unavailable."}{" "}
          <Button ref={refreshButton} variant="subtle" size="compact-xs" onClick={() => refresh()}>Refresh</Button>
        </SfNote>
      </SfSection>
    ) : null;
  }

  const real = status.runtime === "onnx";
  const canChange = real && status.ready && status.can_configure && !status.protected && status.edition !== "edge";
  return (
    <SfSection className="sf-model-status" title="Face recognition" aria-label="Face recognition">
      <SfStatusLine tone={status.ready ? "ok" : "warn"} icon={status.ready ? IconCheck : IconAlertTriangle}
        action={canChange ? (
          <Group gap="sm">
            <Button variant="default" disabled={checking || notice === UNKNOWN} onClick={() => { setNotice(""); setReplacing(true); }}>
              Change recognition files…
            </Button>
            <Button variant="default" ref={rollbackButton} loading={checking}
              disabled={!status.rollback_available || notice === UNKNOWN} onClick={prepareRollback}>Use previous files…</Button>
          </Group>
        ) : null}
        title={status.ready ? "Recognition is ready" : "Recognition is paused"}>
        {!status.ready ? recognitionGuidance(status.error_code, "Ask an administrator to check your files.")
          : real ? null : "Demo mode simulates results. Do not use them to identify anyone."}
      </SfStatusLine>
      {real && status.usage?.usage_basis === "noncommercial-research" ? (
        <SfNote tone="warn" role="status">
          <b>Non-commercial research only. </b>Business or paid use is prohibited under this declaration.
        </SfNote>
      ) : null}
      {canChange ? (
        <>
          {checking ? <Text role="status" size="sm">Checking the previous files…</Text> : null}
          {!status.rollback_available && !notice ? (
            <Text size="sm" c="dimmed">{status.previous_bundle_retained
              ? "The previous files don’t work with this library. Keep using your current files."
              : "No previous files are available. You can choose new files instead."}</Text>
          ) : null}
          <ConfirmDialog opened={Boolean(rollback)} tone="caution" title="Switch back?"
            message="SentriFace will use your previous files to find and compare faces in photos."
            actionLabel="Switch back" returnFocus={false} onClose={() => {
              closeRollback();
              showToast("Cancelled. Your current files are still in use.");
            }} onConfirm={executeRollback}>
            {switching ? <Text role="status" size="sm">Switching back…</Text> : null}
          </ConfirmDialog>
          <Modal opened={replacing} onClose={() => setReplacing(false)} fullScreen withCloseButton={false}
            closeOnEscape={!changing} padding={0} classNames={{ body: "sf-model-replace" }} aria-label="Change recognition files">
            {replacing ? <ModelSetup status={status} replacing onCancel={() => setReplacing(false)} onBusy={setChanging}
              onActivated={async () => { setReplacing(false); await refresh(); onChanged?.(); }} /> : null}
          </Modal>
        </>
      ) : null}
      {notice ? <SfNote tone="warn" role="alert">{notice}{" "}
        {notice === UNKNOWN ? <Button ref={refreshButton} variant="subtle" size="compact-xs" onClick={async () => {
          if (await refresh()) {
            setNotice("");
            requestAnimationFrame(() => rollbackButton.current?.focus());
          }
        }}>Refresh</Button> : null}
      </SfNote> : null}
    </SfSection>
  );
}
