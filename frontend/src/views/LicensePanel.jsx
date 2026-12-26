import { useState } from "react";
import { Button, CopyButton, Group, Textarea } from "@mantine/core";
import { IconAlertTriangle, IconCheck, IconInfoCircle, IconKey, IconRefresh } from "@tabler/icons-react";
import { SfNote, SfRow, SfRows, SfStatusLine } from "../components/R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";

const titleCase = (value) => String(value || "").replace(/[_-]+/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function validity(license) {
  if (!license) return "";
  return license.expires_at ? `valid until ${formatSystemDate(license.expires_at)} at ${formatSystemTime(license.expires_at)}` : "does not expire";
}

function MachineIdRow({ machineId }) {
  if (!machineId) return null;
  return (
    <SfRow title="Machine ID" description="Give this to your supplier to get a license for this computer. It contains no Windows identifier.">
      <code className="num sf-machine-id">{machineId}</code>
      <CopyButton value={machineId}>{({ copied, copy }) => (
        <Button size="xs" variant="default" leftSection={copied ? <IconCheck size={13} /> : null} onClick={copy} aria-label="Copy Machine ID">{copied ? "Copied" : "Copy"}</Button>
      )}</CopyButton>
    </SfRow>
  );
}

// r4 settings.js panes.licence (activated / not enforced) and SF.gates.license
// (activation required). The license authority decides every state shown here.
export function LicensePanel({ license, canActivate = false }) {
  const [token, setToken] = useState("");
  const [replacing, setReplacing] = useState(false);
  const status = license?.status;
  const licensed = Boolean(status?.licensed);
  const enforced = Boolean(status?.enforced);
  const details = status?.license;

  const activate = async () => {
    if (!token.trim()) return;
    try {
      await license.activate(token.trim());
      setToken("");
      setReplacing(false);
    } catch { /* The activation panel shows the authority’s response. */ }
  };

  const activationForm = (
    <div className="sf-activation-form">
      <Textarea
        label="Offline license"
        description="Paste the complete license issued for this computer. Nothing is checked online."
        inputWrapperOrder={["label", "input", "description", "error"]}
        placeholder="SFE3.…"
        value={token}
        onChange={(event) => setToken(event.currentTarget.value)}
        minRows={4}
        maxLength={16384}
        autosize
        classNames={{ input: "sf-license-input" }}
      />
      {license.error ? <SfNote tone="crit" role="alert">{license.error}</SfNote> : null}
      <Group justify="flex-end" gap={8}>
        {replacing
          ? <Button variant="default" disabled={license.activating} onClick={() => { setToken(""); setReplacing(false); }}>Cancel</Button>
          : <Button variant="default" leftSection={<IconRefresh size={14} />} onClick={license.refresh}>Refresh</Button>}
        <Button leftSection={<IconKey size={14} />} loading={license.activating} disabled={!token.trim()} onClick={activate}>{replacing ? "Replace license" : "Activate"}</Button>
      </Group>
    </div>
  );

  if (!status) {
    return license?.error
      ? <SfStatusLine tone="crit" icon={IconAlertTriangle} title="License status is unavailable" role="alert" action={<Button size="xs" variant="default" onClick={license.refresh}>Try again</Button>}>{license.error}</SfStatusLine>
      : <SfStatusLine tone="neutral" icon={IconKey} title="Checking the license…">Reading the license stored on this computer.</SfStatusLine>;
  }

  if (enforced && !licensed) {
    return (
      <div className="license-panel sf-activation">
        <section className="sf-activation-box" aria-label="Activation required">
          <div className="sf-gate-mark" aria-hidden="true"><IconKey size={22} stroke={1.6} /></div>
          <div role="alert">
            <h3 className="sf-gate-title">Activation required</h3>
            <p className="sf-gate-text">SentriFace needs a license issued for this computer. Send the Machine ID to your supplier, then paste the license they return.</p>
          </div>
          {status.code && status.code !== "license_required" && status.message ? <SfNote tone="warn" role="alert">{status.message}</SfNote> : null}
          {status.machine_id ? (
            <SfRows compact className="sf-activation-rows">
              <div className="sf-r">
                <span className="sf-muted">Machine ID</span>
                <code className="num sf-machine-id sf-grow">{status.machine_id}</code>
                <CopyButton value={status.machine_id}>{({ copied, copy }) => (
                  <Button size="xs" variant="default" onClick={copy} aria-label="Copy Machine ID">{copied ? "Copied" : "Copy"}</Button>
                )}</CopyButton>
              </div>
            </SfRows>
          ) : null}
          {canActivate ? activationForm : (
            <SfNote tone="warn">An administrator must activate this installation. Backup, restore, integrity recovery, and support remain available.</SfNote>
          )}
          <p className="sf-cap sf-activation-foot">People, Events and recognition are unavailable until a license is activated. Backups, restore, integrity and support still work from Settings.</p>
        </section>
      </div>
    );
  }

  return (
    <div className="license-panel">
      {licensed ? (
        <SfStatusLine tone="ok" icon={IconCheck} title={license.justActivated ? "Activated just now" : "Activated"}>
          {[titleCase(details?.profile), titleCase(details?.license_type), validity(details)].filter(Boolean).join(" · ")}
        </SfStatusLine>
      ) : (
        <SfStatusLine tone="neutral" icon={IconInfoCircle} title="Activation is not required">{status.message || "This installation does not check a license."}</SfStatusLine>
      )}
      {!replacing && license?.error ? <SfNote tone="crit" role="alert" className="sf-gap-bottom">{license.error}</SfNote> : null}
      <SfRows>
        <MachineIdRow machineId={status.machine_id} />
        {licensed ? <SfRow title="License ID" description={<code className="num">{details?.license_id}</code>} /> : null}
        {licensed ? <SfRow title="Profile" description={titleCase(details?.profile)} /> : null}
        {licensed ? <SfRow title="Edition" description={`Edge · ${titleCase(details?.edition)}`} /> : null}
        {licensed ? <SfRow title="Type" description={[titleCase(details?.license_type), validity(details)].filter(Boolean).join(" · ")} /> : null}
        {licensed && details?.issued_at ? <SfRow title="Issued" description={formatSystemDate(details.issued_at)} /> : null}
        {!licensed && !status.machine_id ? <SfRow title="License" description="No license is needed while licensing is not enforced." /> : null}
        {!licensed && !enforced && status.development_profile ? <SfRow title="Profile" description={`${titleCase(status.development_profile)} · Simulated for source development. No license is active.`} /> : null}
      </SfRows>
      {licensed && canActivate && replacing && activationForm}
      <Group justify="flex-end" mt={12}>
        {licensed && canActivate && !replacing && <Button size="xs" onClick={() => setReplacing(true)}>Replace license…</Button>}
        <Button size="xs" variant="default" leftSection={<IconRefresh size={13} />} onClick={license.refresh}>Refresh</Button>
      </Group>
    </div>
  );
}
