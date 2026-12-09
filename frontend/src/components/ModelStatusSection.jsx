import { useState } from "react";
import { Button, Modal } from "@mantine/core";
import { IconAlertTriangle, IconCheck } from "@tabler/icons-react";

import { ModelSetup, useModelStatus } from "./ModelGate.jsx";
import { SfKeyValues, SfNote, SfRow, SfRows, SfSection, SfStatusLine, SfTag } from "./R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";

const USE_LABELS = {
  "noncommercial-research": "Personal or research",
  "commercial-license": "Business or paid use",
  "permissive-license": "Business or paid use (open licence)",
};

// Issue #122 A8: r4 settings.js panes.models in System details: whether recognition is ready,
// the two installed files, and, for an Administrator, replacing them through the same verified
// setup screen. The current files stay active until the new pair passes every check.
export function ModelStatusSection({ onChanged }) {
  const { status, refresh, error } = useModelStatus();
  const [replacing, setReplacing] = useState(false);
  if (!status) {
    return error ? <SfSection title="Face recognition"><SfNote tone="warn" role="alert"><b>Model status is unavailable. </b>
      <Button variant="subtle" size="compact-xs" onClick={() => refresh()}>Refresh</Button></SfNote></SfSection> : null;
  }
  const real = status.runtime === "onnx";
  const active = status.active_bundle;
  const usage = status.usage || {};
  const ready = status.ready;
  const tag = ready ? <SfTag tone="pos" icon={IconCheck}>Ready</SfTag> : <SfTag tone="warn" icon={IconAlertTriangle}>Not ready</SfTag>;
  return (
    <SfSection title="Face recognition" aria-label="Face recognition">
      <SfStatusLine tone={ready ? "ok" : "warn"} icon={ready ? IconCheck : IconAlertTriangle}
        title={ready ? "Recognition is ready" : "Recognition is not ready"}>
        {!ready ? "A model file changed or is missing. Recognition is paused until the files are replaced."
          : real ? "Both models are installed and were verified when they were activated."
            : "Development components are in use. They are not real face models."}
      </SfStatusLine>
      <SfRows>
        <SfRow title="Face finder" description={real ? "Finds faces in a photo. Installed and verified." : "Development component."}>{tag}</SfRow>
        <SfRow title="Face comparer" description={real ? "Compares a face with the people on file. Installed and verified." : "Development component."}>{tag}</SfRow>
        {real && status.can_configure ? (
          <SfRow title="Replace model files" description="Models are installed from files you provide. Nothing is downloaded.">
            <Button variant="default" onClick={() => setReplacing(true)}>Show install screen</Button>
          </SfRow>
        ) : null}
      </SfRows>
      {real && active ? (
        <SfKeyValues label="Installed models" rows={[
          ["Use", USE_LABELS[usage.usage_basis] || "Not recorded"],
          usage.licensor ? ["Model supplier", usage.licensor] : null,
          usage.license_name ? ["Model licence", usage.license_name] : null,
          ["Activated", active.activated_at ? `${formatSystemDate(active.activated_at)} · ${formatSystemTime(active.activated_at)}` : "Not recorded"],
          ["Activated by", usage.authorized_by || "Not recorded"],
          ["Earlier files kept", status.rollback_available ? "Yes, the previous pair is kept" : "No"],
        ].filter(Boolean)} />
      ) : null}
      <Modal opened={replacing} onClose={() => setReplacing(false)} fullScreen withCloseButton={false} padding={0}
        classNames={{ body: "sf-model-replace" }} aria-label="Replace model files">
        {replacing ? <ModelSetup status={status} replacing onCancel={() => setReplacing(false)}
          onActivated={async () => { setReplacing(false); await refresh(); onChanged?.(); }} /> : null}
      </Modal>
    </SfSection>
  );
}
