import { useRef, useState } from "react";
import { Button, Modal } from "@mantine/core";
import { IconAlertTriangle, IconCheck } from "@tabler/icons-react";

import { ModelSetup, componentSummary, useModelStatus } from "./ModelGate.jsx";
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
  // Issue #122 A13: "Use previous model files…" reuses the server's rollback preparation and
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
      setRollbackError(failure?.message || "The earlier model files could not be checked.");
      if (failure?.code === "model_rollback_unavailable" || failure?.code === "model_library_incompatible") await refresh();
    } finally {
      setPreparingRollback(false);
    }
  };
  const executeRollback = async () => {
    try {
      await apiPost("/api/models/rollback/execute", {
        token: rollback.preparation.token, operation_id: rollback.operationId,
        reason: "Administrator returned to the previous model files",
      }, { silent: true, timeoutMs: 10 * 60 * 1000 });
    } catch (failure) {
      // A refused preparation cannot be confirmed again; it is prepared afresh from the row.
      if (failure?.payload?.retry) {
        closeRollback();
        setRollbackError(failure.message);
        await refresh();
        return;
      }
      throw failure;
    }
    setRollback(null);
    showToast("Recognition is using the previous model files");
    await refresh();
    onChanged?.();
  };
  if (!status) {
    return error ? <SfSection title="Face recognition"><SfNote tone="warn" role="alert"><b>Model status is unavailable. </b>
      <Button variant="subtle" size="compact-xs" onClick={() => refresh()}>Refresh</Button></SfNote></SfSection> : null;
  }
  const real = status.runtime === "onnx";
  const active = status.active_bundle;
  const usage = status.usage || {};
  const ready = status.ready;
  const canChange = real && status.can_configure && !status.protected && status.edition !== "edge";
  const tag = ready ? <SfTag tone="pos" icon={IconCheck}>Ready</SfTag> : <SfTag tone="warn" icon={IconAlertTriangle}>Not ready</SfTag>;
  return (
    <SfSection className="sf-model-status" title="Face recognition" aria-label="Face recognition">
      <SfStatusLine tone={ready ? "ok" : "warn"} icon={ready ? IconCheck : IconAlertTriangle}
        title={ready ? "Recognition is ready" : "Recognition is not ready"}>
        {!ready ? "A model file changed or is missing. Recognition is paused until the files are replaced."
          : real ? "Both models are installed and were verified when they were activated."
            : "Development components are in use. They are not real face models."}
      </SfStatusLine>
      {real && active && usage.usage_basis === "noncommercial-research" ? (
        <SfNote tone="warn" role="status">
          <b>Non-commercial research models are active. </b>
          The declaration limits use to non-commercial research. Check the model licence for the uses it permits.
        </SfNote>
      ) : null}
      <SfRows>
        <SfRow title="Face finder" description={real ? "Finds faces in a photo." : "Development component."}>{tag}</SfRow>
        <SfRow title="Face comparer" description={real ? "Provides face embeddings for matching." : "Development component."}>{tag}</SfRow>
        {canChange ? (
          <SfRow title="Replace model files" description="Models are installed from files you provide. Nothing is downloaded.">
            <Button variant="default" onClick={() => setReplacing(true)}>Show install screen</Button>
          </SfRow>
        ) : null}
        {canChange && active ? (
          <SfRow title="Use previous model files" description={status.rollback_available
            ? "Go back to the pair that was active before these files. The current files stay in use until the switch succeeds."
            : status.previous_bundle_retained
              ? "The earlier files are kept, but this library cannot switch to that pair."
              : "No earlier model files are kept on this computer."}>
            <Button ref={rollbackButton} variant="default" loading={preparingRollback} disabled={!status.rollback_available} onClick={prepareRollback}>Use previous model files…</Button>
          </SfRow>
        ) : null}
      </SfRows>
      {canChange && rollbackError ? <SfNote tone="crit" role="alert"><b>The earlier model files were not used. </b>{rollbackError}</SfNote> : null}
      {canChange ? <ConfirmDialog
        opened={Boolean(rollback)}
        tone="caution"
        title="Use the previous model files?"
        message="Recognition will use the earlier pair from now on. The current files are kept, so you can return to them later with Replace model files."
        item={rollback ? {
          name: componentSummary(rollback.preparation.bundle),
          detail: rollback.preparation.expires_at ? `Checked · Confirm before ${formatSystemTime(rollback.preparation.expires_at)}` : "Checked",
        } : null}
        actionLabel="Use previous files"
        returnFocus={false}
        onClose={closeRollback}
        onConfirm={executeRollback}
      /> : null}
      {real && active ? (
        <SfKeyValues className="sf-rows" label="Installed models" rows={[
          ["Use", USE_LABELS[usage.usage_basis] || "Not recorded"],
          usage.licensor ? ["Model supplier", usage.licensor] : null,
          usage.license_name ? ["Model licence", usage.license_name] : null,
          ["Activated", active.activated_at ? `${formatSystemDate(active.activated_at)} · ${formatSystemTime(active.activated_at)}` : "Not recorded"],
          status.can_configure ? ["Declared by", usage.authorized_by || "Not recorded"] : null,
          canChange && ["Earlier files kept", status.previous_bundle_retained ? "Yes, the previous pair is kept" : "No"],
        ].filter(Boolean)} />
      ) : null}
      {canChange ? <Modal opened={replacing} onClose={() => setReplacing(false)} fullScreen withCloseButton={false} padding={0}
        classNames={{ body: "sf-model-replace" }} aria-label="Replace model files">
        {replacing ? <ModelSetup status={status} replacing onCancel={() => setReplacing(false)}
          onActivated={async () => { setReplacing(false); await refresh(); onChanged?.(); }} /> : null}
      </Modal> : null}
    </SfSection>
  );
}
