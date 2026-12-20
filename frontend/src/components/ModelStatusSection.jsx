import { useRef, useState } from "react";
import { Button, Modal } from "@mantine/core";
import { IconAlertTriangle, IconCheck } from "@tabler/icons-react";

import { recognitionGuidance } from "../utils/recognitionCopy.js";
import { ModelSetup, useModelStatus } from "./ModelGate.jsx";
import { ConfirmDialog } from "./ConfirmDialog.jsx";
import { useApiClient } from "../hooks/useApiClient.js";
import { SfKeyValues, SfNote, SfRow, SfRows, SfSection, SfStatusLine, SfTag } from "./R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";

const USE_LABELS = {
  "noncommercial-research": "Non-commercial research",
  "commercial-license": "Business or paid use",
  "permissive-license": "Business or paid use (open licence)",
};

// Issue #122 A8: r4 settings.js panes.models in System details: whether recognition is ready,
// the two installed files, and, for an Administrator, replacing them through the same verified
// setup screen. The current files stay active until the new pair passes every check.
export function ModelStatusSection({ onChanged }) {
  const { status, refresh, error } = useModelStatus();
  const { apiPost, showToast } = useApiClient();
  const [replacing, setReplacing] = useState(false);
  // Issue #122 A13: "Use previous files…" reuses the server's rollback preparation and
  // execution. The current pair stays active until execution commits; a stale, expired or failed
  // preparation is reported here and can simply be prepared again.
  const [rollback, setRollback] = useState(null);
  const [preparingRollback, setPreparingRollback] = useState(false);
  const [rollbackError, setRollbackError] = useState("");
  // The action shows a loading state while it prepares, so the dialog cannot capture it as the
  // element to return to; focus is returned to it explicitly.
  const rollbackButton = useRef(null);
  const closeRollback = () => {
    setRollback(null);
    requestAnimationFrame(() => rollbackButton.current?.focus());
  };
  const prepareRollback = async () => {
    setPreparingRollback(true);
    setRollbackError("");
    try {
      const next = await apiPost("/api/models/rollback/prepare", {}, { silent: true, timeoutMs: 10 * 60 * 1000 });
      setRollback({ preparation: next.preparation, operationId: crypto.randomUUID() });
    } catch (failure) {
      setRollbackError(recognitionGuidance(failure?.code, "The earlier files could not be checked. Try again."));
      if (failure?.code === "model_rollback_unavailable" || failure?.code === "model_library_incompatible") await refresh();
    } finally {
      setPreparingRollback(false);
    }
  };
  const executeRollback = async () => {
    try {
      const next = await apiPost("/api/models/rollback/execute", {
        token: rollback.preparation.token, operation_id: rollback.operationId,
        reason: "Administrator returned to the previous model files",
      }, { silent: true, timeoutMs: 10 * 60 * 1000 });
      if (next.result?.committed && next.ready) {
        showToast("Switched to the previous recognition files");
      } else {
        setRollbackError("Check which files are in use before continuing.");
      }
    } catch (failure) {
      // A refused preparation cannot be confirmed again; it is prepared afresh from the row.
      if (failure?.payload?.retry) {
        closeRollback();
        setRollbackError(recognitionGuidance(failure.code));
        await refresh();
        return;
      }
      const displayError = new Error(recognitionGuidance(failure?.code, "Check System details before trying again."));
      displayError.code = failure?.code;
      throw displayError;
    }
    setRollback(null);
    await refresh();
    onChanged?.();
  };
  if (!status || error) {
    return error ? <SfSection title="Face recognition"><SfNote tone="warn" role="alert"><b>Recognition status is unavailable. </b>
      <Button variant="subtle" size="compact-xs" onClick={() => refresh()}>Refresh</Button></SfNote></SfSection> : null;
  }
  const real = status.runtime === "onnx";
  const active = status.active_bundle;
  const usage = status.usage || {};
  const ready = status.ready;
  const tag = ready ? <SfTag tone="pos" icon={IconCheck}>Ready</SfTag> : <SfTag tone="warn" icon={IconAlertTriangle}>Not ready</SfTag>;
  return (
    <SfSection className="sf-model-status" title="Face recognition" aria-label="Face recognition">
      <SfStatusLine tone={ready ? "ok" : "warn"} icon={ready ? IconCheck : IconAlertTriangle}
        title={ready ? "Recognition is ready" : "Recognition is not ready"}>
        {!ready ? recognitionGuidance(status.error_code, "Recognition is paused. Ask an administrator to check the files.")
          : real ? "Face finding and matching are available."
            : "Demo mode simulates results. Do not use them to identify anyone."}
      </SfStatusLine>
      {real && active && usage.usage_basis === "noncommercial-research" ? (
        <SfNote tone="warn" role="status">
          <b>Non-commercial research only. </b>
          Business or paid use is prohibited under this declaration. Check the licence before use.
        </SfNote>
      ) : null}
      <SfRows>
        <SfRow title="Face finder" description={real ? "Finds faces in a photo." : "Simulated for testing."}>{tag}</SfRow>
        <SfRow title="Face matching" description={real ? "Compares faces across photos." : "Simulated for testing."}>{tag}</SfRow>
        {real && status.can_configure ? (
          <SfRow title="Replace recognition files" description="Choose a face finder and face matching file on this computer.">
            <Button variant="default" onClick={() => setReplacing(true)}>Show install screen</Button>
          </SfRow>
        ) : null}
        {real && status.can_configure && active ? (
          <SfRow title="Use previous files" description={status.rollback_available
            ? "Go back to the pair that was active before these files. The current files stay in use until the switch succeeds."
            : status.previous_bundle_retained
              ? "The earlier files are kept, but this library cannot switch to that pair."
              : "No earlier files are kept on this computer."}>
            <Button ref={rollbackButton} variant="default" loading={preparingRollback} disabled={!status.rollback_available} onClick={prepareRollback}>Use previous files…</Button>
          </SfRow>
        ) : null}
      </SfRows>
      {rollbackError ? <SfNote tone="crit" role="alert"><b>The switch could not be confirmed. </b>{rollbackError}</SfNote> : null}
      <ConfirmDialog
        opened={Boolean(rollback)}
        tone="caution"
        title="Use the previous files?"
        message="Recognition will use the earlier pair from now on. The current files are kept, so you can return to them later with Replace recognition files."
        item={rollback ? {
          name: "Previous face finder and face matching files",
          detail: rollback.preparation.expires_at ? `Checked · Confirm before ${formatSystemTime(rollback.preparation.expires_at)}` : "Checked",
        } : null}
        actionLabel="Use previous files"
        returnFocus={false}
        onClose={closeRollback}
        onConfirm={executeRollback}
      />
      {real && active ? (
        <SfKeyValues className="sf-rows" label="Recognition files" rows={[
          ["Use", Object.hasOwn(USE_LABELS, usage.usage_basis) ? USE_LABELS[usage.usage_basis] : "Not recorded"],
          usage.licensor ? ["Supplier", "Recorded"] : null,
          usage.license_name ? ["Licence", "Recorded"] : null,
          ["Activated", active.activated_at ? `${formatSystemDate(active.activated_at)} · ${formatSystemTime(active.activated_at)}` : "Not recorded"],
          status.can_configure ? ["Declared by", usage.authorized_by || "Not recorded"] : null,
          ["Earlier files kept", status.previous_bundle_retained ? "Yes, the previous pair is kept" : "No"],
        ].filter(Boolean)} />
      ) : null}
      <Modal opened={replacing} onClose={() => setReplacing(false)} fullScreen withCloseButton={false} padding={0}
        classNames={{ body: "sf-model-replace" }} aria-label="Replace recognition files">
        {replacing ? <ModelSetup status={status} replacing onCancel={() => setReplacing(false)}
          onActivated={async () => { setReplacing(false); await refresh(); onChanged?.(); }} /> : null}
      </Modal>
    </SfSection>
  );
}
