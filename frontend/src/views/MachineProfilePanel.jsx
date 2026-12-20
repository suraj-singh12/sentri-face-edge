import { useState } from "react";
import { Button } from "@mantine/core";
import { IconCheck, IconRefresh } from "@tabler/icons-react";
import { SameDriveWarning } from "../components/RecoveryGate.jsx";
import { RecoveryCodeDialog } from "../components/RecoveryCodeDialog.jsx";
import { SafetyCopyDriveSelector } from "../components/SafetyCopyDriveSelector.jsx";
import { ModelStatusSection } from "../components/ModelStatusSection.jsx";
import { SfKeyValues, SfNote, SfSection, SfTag } from "../components/R4Layout.jsx";
import { formatSystemDate, formatSystemTime } from "../utils.js";
import { useApiClient } from "../hooks/useApiClient.js";
import { recoveryAttentionText } from "../recoveryStatus.js";

// r4 settings.js panes.technical: Safety copy, Profile, Machine and Security enforcement, with
// r4 panes.models (Face recognition) after the Profile (Issue #122 A8).
export function MachineProfilePanel({ profile, onRefresh, onConfigureRecovery, canConfigureRecovery = false }) {
  const { apiPost } = useApiClient();
  const [recoveryCode, setRecoveryCode] = useState("");
  const [savedSharesDrive, setSavedSharesDrive] = useState(false);
  const [checking, setChecking] = useState(false);
  const [codeBusy, setCodeBusy] = useState(false);
  // #115: an unacknowledged code can be shown again; "I saved the code" records the confirmation.
  const recoveryCodeAction = async (saved) => {
    if (!canConfigureRecovery || codeBusy) return;
    setCodeBusy(true);
    try {
      const result = await apiPost("/api/recovery/code", { saved });
      setRecoveryCode(result.recovery_code || "");
      if (saved) onRefresh?.();
    } catch (error) {
      console.error(error);
    } finally {
      setCodeBusy(false);
    }
  };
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
  // #115: only a copy proven against the retained recovery code counts as the last usable copy.
  const lastExternal = recovery.last_external_backup
    ? `${formatSystemDate(recovery.last_external_backup)} · ${formatSystemTime(recovery.last_external_backup)}`
    : "None";
  const recoverability = recovery.recoverability || readiness.recoverability || "no-proven-copy";
  const recoverable = recoverability === "usable"
    ? "Yes. A stored copy was checked with the recovery kit and code."
    : !configured ? "No. No safety-copy drive is set up."
      : recoverability === "destination-unavailable" || !recovery.destination_available ? "No. The drive is not available."
        : recoverability === "verification-failed" ? "No. The latest recovery check failed."
          : recovery.recovery_code_pending ? "Not yet. Confirm that you saved the recovery code."
            : !recovery.recovery_kit_present ? "No. The recovery kit is missing."
              : recoverability === "unconfirmed" ? "Not yet. A copy is stored but has not been proven usable."
                : "No. No proven copy is stored yet.";
  const attention = recoveryAttentionText(recovery.automatic_backup_status);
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
            ["Last usable copy", lastExternal],
            ["Stored copies", configured && limit ? `${stored} · usually up to ${limit}` : String(stored)],
            ["Can be recovered", recoverable],
          ]} />
          {attention ? <p className="sf-cap sf-gap-bottom" role="status">{attention}</p> : null}
          {canConfigureRecovery && recovery.recovery_code_pending && !recoveryCode ? (
            <div className="sf-gap-bottom">
              <Button size="xs" variant="default" loading={codeBusy} onClick={() => recoveryCodeAction(false)}>Show recovery code</Button>
            </div>
          ) : null}
          {recovery.destination_shares_data_drive ? <div className="sf-gap-bottom"><SameDriveWarning /></div> : null}
          {canConfigureRecovery ? (
            <div className="sf-system-actions">
              <SafetyCopyDriveSelector label="Change safety-copy folder" title="Change safety-copy folder"
                buttonProps={configured ? undefined : { variant: "filled" }}
                onSave={onConfigureRecovery} onSaved={result => { setSavedSharesDrive(Boolean(result.destination_shares_data_drive)); setChecking(result.automatic_backup_status === "verification-pending"); setRecoveryCode(result.recovery_code || ""); }} />
              <span className="sf-cap">Keep your existing recovery code when changing drives.</span>
            </div>
          ) : <p className="sf-cap sf-system-actions">Changing the safety copy needs an Administrator.</p>}
        </div>
      </SfSection>

      <RecoveryCodeDialog
        code={recoveryCode}
        title="Save this recovery code now"
        sharesDataDrive={savedSharesDrive}
        checking={checking}
        busy={codeBusy}
        acknowledgeLabel="I saved the code"
        onAcknowledge={() => recoveryCodeAction(true)}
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
        ["System type", systemType(hardware.architecture)],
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
            ? `Recognition ${offline.real_model_running ? "running" : "allowed"} — installed app protection not verified`
            : "Not verified — the installed app requires network protection"],
        ["Application socket guard", offline.outbound_socket_guard ? "Blocked except loopback" : "Guard unavailable"],
      ]} />
      <Button variant="default" leftSection={<IconRefresh size={14} />} onClick={onRefresh}>Refresh</Button>
    </div>
  );
}

function systemType(architecture) {
  if (/^(x86_64|amd64|arm64|aarch64)$/i.test(architecture)) return "64-bit computer";
  if (/^(x86|i[3-6]86|armv7l)$/i.test(architecture)) return "32-bit computer";
  return "Unknown";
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
