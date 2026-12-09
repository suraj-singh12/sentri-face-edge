import { useState } from "react";
import { Button } from "@mantine/core";
import { IconCheck, IconRefresh } from "@tabler/icons-react";
import { SameDriveWarning } from "../components/RecoveryGate.jsx";
import { RecoveryCodeDialog } from "../components/RecoveryCodeDialog.jsx";
import { SafetyCopyDriveSelector } from "../components/SafetyCopyDriveSelector.jsx";
import { ModelStatusSection } from "../components/ModelStatusSection.jsx";
import { SfKeyValues, SfNote, SfSection, SfTag } from "../components/R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";

// r4 settings.js panes.technical: Safety copy, Profile, Machine and Security enforcement, with
// r4 panes.models (Face recognition) after the Profile (Issue #122 A8).
export function MachineProfilePanel({ profile, onRefresh, onConfigureRecovery, canConfigureRecovery = false }) {
  const [recoveryCode, setRecoveryCode] = useState("");
  const [savedSharesDrive, setSavedSharesDrive] = useState(false);
  if (!profile) {
    return <SfNote tone="warn" role="alert"><b>System details are unavailable. </b><Button variant="subtle" size="compact-xs" onClick={onRefresh}>Refresh</Button></SfNote>;
  }
  const hardware = profile.hardware || {};
  const recovery = profile.recovery || {};
  const readiness = profile.recovery_readiness || {};
  const configured = Boolean(recovery.destination);
  const status = readiness.ready
    ? { tone: "pos", icon: IconCheck, label: "Ready" }
    : configured ? { tone: "warn", label: "Check the drive" } : { tone: "warn", label: "Action required" };
  const stored = Number(recovery.external_backup_count || 0);
  const limit = recovery.external_retention_limit;
  const lastExternal = recovery.last_external_backup
    ? `${formatSystemDate(recovery.last_external_backup)} · ${formatSystemTime(recovery.last_external_backup)}`
    : "None";
  const recoverable = readiness.ready
    ? "Yes. The drive, recovery kit and a stored copy are present."
    : !configured ? "No. No safety-copy drive is set up."
      : !recovery.destination_available ? "No. The drive is not available."
        : !recovery.recovery_kit_present ? "No. The recovery kit is missing."
          : !stored ? "No. No copy has been stored yet."
            : "No. Check the drive and the recovery kit.";
  const security = profile.storage_security || {};
  const offline = profile.offline_enforcement || {};
  return (
    <div className="sf-system">
      <p className="sf-page-lead">The safety copy, the system profile SentriFace chose, and how this computer is protected.</p>
      <SfSection title="Safety copy" aria-label="Safety copy">
        <div className="sf-card pad">
          <div className="sf-system-head">
            <div className="sf-grow">
              <b>Automatic encrypted backups to a separate or removable drive</b>
              <div className="sf-cap">Separate from Backups &amp; restore. This is what brings SentriFace back after this computer is lost.</div>
            </div>
            <SfTag tone={status.tone} icon={status.icon}>{status.label}</SfTag>
          </div>
          <SfKeyValues label="Safety copy status" rows={[
            ["Destination", recovery.destination || "Not configured"],
            ["Drive available", configured ? (recovery.destination_available ? "Yes" : "No") : "—"],
            ["Separate drive", configured ? (recovery.destination_shares_data_drive ? "No — same drive as SentriFace data" : "Yes") : "—"],
            ["Recovery kit", recovery.recovery_kit_present ? "Present" : "Missing"],
            ["Last copy", lastExternal],
            ["Stored copies", limit ? `${stored} of up to ${limit}` : String(stored)],
            ["Can be recovered", recoverable],
          ]} />
          {recovery.destination_shares_data_drive ? <div className="sf-gap-bottom"><SameDriveWarning /></div> : null}
          {canConfigureRecovery ? (
            <div className="sf-system-actions">
              <SafetyCopyDriveSelector label="Change safety-copy folder" title="Change safety-copy folder"
                buttonProps={configured ? undefined : { variant: "filled" }}
                onSave={onConfigureRecovery} onSaved={result => { setSavedSharesDrive(Boolean(result.destination_shares_data_drive)); setRecoveryCode(result.recovery_code || ""); }} />
              <span className="sf-cap">Saving issues a new recovery code, shown once.</span>
            </div>
          ) : <p className="sf-cap sf-system-actions">Changing the safety copy needs an Administrator.</p>}
        </div>
      </SfSection>

      <RecoveryCodeDialog
        code={recoveryCode}
        title="Save this recovery code now"
        sharesDataDrive={savedSharesDrive}
        acknowledgeLabel="I saved the code"
        onAcknowledge={() => setRecoveryCode("")}
      />

      <SfSection title="Profile" aria-label="Profile">
        <div className="sf-card pad">
          <div className="sf-system-head">
            <SfTag tone="accent">{String(profile.hardware_tier || "unknown").toUpperCase()}</SfTag>
            <b>Why SentriFace selected the {profile.hardware_tier || "current"} profile</b>
          </div>
          <p className="sf-muted sf-system-reason">{profileReason(hardware, profile.hardware_tier)}</p>
        </div>
      </SfSection>
      <ModelStatusSection onChanged={onRefresh} />
      <ProfileRows title="Machine" items={[
        ["Operating system", hardware.operating_system || "Unknown"],
        ["Architecture", hardware.architecture || "Unknown"],
        ["Logical CPU threads", hardware.cpu_count ?? "Unknown"],
        ["Physical memory", hardware.memory_gb == null ? "Unavailable" : `${hardware.memory_gb} GB`],
      ]} />
      <ProfileRows title="Security enforcement" items={[
        ["Encrypted records", security.database_encrypted ? "Yes (SQLCipher)" : "No"],
        ["Managed images", security.managed_files_encrypted ? "Encrypted (AES-256-GCM)" : "Not encrypted"],
        ["Managed backups", security.managed_backups_encrypted ? "Encrypted" : "Not encrypted"],
        ["Persistent logs", security.persistent_logs_encrypted ? "Encrypted" : "Not encrypted"],
        ["Master key", security.key_protection || "Unknown"],
        ["Server listener", offline.loopback_only ? "127.0.0.1 only" : "Unknown"],
        ["Network boundary", offline.os_network_enforced
          ? `Enforced (${offline.os_network_mechanism})`
          : offline.source_runtime_admitted
            ? `Source ONNX ${offline.real_model_running ? "running" : "admitted"} — packaged OS boundary not verified`
            : "Not verified — packaged real-model startup requires OS policy"],
        ["Application socket guard", offline.outbound_socket_guard ? "Blocked except loopback" : "Guard unavailable"],
      ]} />
      <Button variant="default" leftSection={<IconRefresh size={14} />} onClick={onRefresh}>Refresh</Button>
    </div>
  );
}

function profileReason(hardware, tier) {
  const facts = [
    hardware.cpu_count != null ? `${hardware.cpu_count} logical CPU threads` : "",
    hardware.memory_gb != null ? `${hardware.memory_gb} GB of memory` : "",
  ].filter(Boolean).join(" and ");
  const rule = "Profiles are low, medium or high. SentriFace chooses one at startup and it is not edited here.";
  if (hardware.reason && !facts) return `${hardware.reason}. ${rule}`;
  return `${facts ? `${facts}. ` : ""}${tier ? "" : "SentriFace selected conservative settings for this machine. "}${rule}`;
}

function ProfileRows({ title, items }) {
  return (
    <SfSection title={title} aria-label={title}>
      <div className="sf-rows compact">
        {items.map(([label, value]) => (
          <div key={label} className="sf-r">
            <span className="sf-r-key">{label}</span>
            <span className="num sf-system-value">{value ?? "-"}</span>
          </div>
        ))}
      </div>
    </SfSection>
  );
}
