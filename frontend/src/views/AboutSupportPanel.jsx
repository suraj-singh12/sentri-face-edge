import { useMemo, useState } from "react";
import { Button } from "@mantine/core";
import { IconCheck, IconClipboard, IconDownload } from "@tabler/icons-react";
import { supportEventName } from "../utils/activityLog.js";
import { SfNote, SfRow, SfRows, SfSection } from "../components/R4Layout.jsx";

export function AboutSupportPanel({ profile, events = [], onExportSupportPackage, canSupport = false }) {
  const [copied, setCopied] = useState(false);
  const [emailCopied, setEmailCopied] = useState(false);
  const [exporting, setExporting] = useState(false);
  const report = useMemo(() => buildDiagnosticReport(profile, events), [events, profile]);

  if (!profile) {
    return <SfNote tone="warn" role="alert"><b>About details are unavailable. </b>Reload app data after SentriFace starts.</SfNote>;
  }

  const application = profile.application || {};

  const copyReport = async () => {
    await copyText(JSON.stringify(report, null, 2));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  const exportPackage = async () => {
    if (exporting) return;
    setExporting(true);
    try {
      await onExportSupportPackage?.();
    } finally {
      setExporting(false);
    }
  };

  const copySupportEmail = async () => {
    await copyText(SUPPORT_EMAIL);
    setEmailCopied(true);
    window.setTimeout(() => setEmailCopied(false), 2000);
  };

  return (
    <div className="about-support-panel">
      <div className="sf-card pad sf-about-product">
        <img src="/sentriface-icon-64.png" alt="" className="about-logo" aria-hidden="true" />
        <div>
          <div className="sf-about-name">SentriFace Edge</div>
          <div className="sf-cap">Version {application.version || "unavailable"} · works offline on this computer</div>
        </div>
      </div>
      <SfSection title="Support" aria-label="Support">
        <SfRows>
          <div className="sf-r">
            <div className="sf-r-main">
              <a href={`mailto:${SUPPORT_EMAIL}`} className="support-email-link">{SUPPORT_EMAIL}</a>
              <div className="sf-r-desc">Email is the only part of support that leaves this computer, and only when you send it.</div>
            </div>
            <div className="sf-r-control">
              <Button size="xs" variant="default" leftSection={emailCopied ? <IconCheck size={13} /> : null} onClick={copySupportEmail}>{emailCopied ? "Email copied" : "Copy email"}</Button>
            </div>
          </div>
          {canSupport ? (
            <SfRow title="Diagnostic report" description="Version, settings and recent errors. No photos, faces, names or database contents.">
              <Button size="xs" variant="default" leftSection={copied ? <IconCheck size={13} /> : <IconClipboard size={13} />} onClick={copyReport}>{copied ? "Report copied" : "Copy report"}</Button>
              <Button size="xs" variant="default" leftSection={<IconDownload size={13} />} loading={exporting} onClick={exportPackage}>Save support file…</Button>
            </SfRow>
          ) : null}
        </SfRows>
        {canSupport ? <p className="sf-cap sf-section-foot">This computer may be offline. Copy the report or save the file, then share it from a device with internet access.</p> : null}
      </SfSection>
      <SfSection title="Keyboard" aria-label="Keyboard">
        <SfRows compact>
          {SHORTCUTS.map(([keys, action]) => (
            <div key={keys} className="sf-r">
              <kbd className="sf-kbd-keys">{keys}</kbd>
              <span>{action}</span>
            </div>
          ))}
        </SfRows>
      </SfSection>
    </div>
  );
}

const SHORTCUTS = [
  ["Ctrl+Space", "Find a person, Event or place"],
  ["Up, Down · Enter", "In Find: move through the results and open one"],
  ["Enter · N · B · S", "In a review: confirm the suggestion, new person, browse People, skip for now"],
  ["Left, Right", "Previous or next face in a review, or photo in the viewer"],
  ["Esc", "Close a dialog, menu or photo"],
];

const SUPPORT_EMAIL = "sentriface-support@gmail.com";

export function buildDiagnosticReport(profile, events = []) {
  const eventCounts = {};
  const eventHistory = events.map((item) => {
    const event = supportEventName(item?.event);
    eventCounts[event] = (eventCounts[event] || 0) + 1;
    return { timestamp: String(item?.timestamp || ""), event };
  });
  const hardware = profile?.hardware || {};
  const storage = profile?.storage_security || {};
  const readiness = profile?.recovery_readiness || {};
  return {
    generated_at: new Date().toISOString(),
    application: {
      name: "SentriFace Edge",
      version: profile?.application?.version,
      database_schema_version: profile?.application?.database_schema_version,
    },
    hardware: {
      cpu_count: hardware.cpu_count ?? null,
      memory_gb: hardware.memory_gb ?? null,
      operating_system: hardware.operating_system || "unknown",
    },
    recognition: {
      demo: profile?.runtime === "dev",
      running: Boolean(profile?.offline_enforcement?.real_model_running),
      research_only: Boolean(profile?.model_usage?.research_only),
    },
    offline_enforcement: {
      loopback_only: Boolean(profile?.offline_enforcement?.loopback_only),
      os_network_enforced: Boolean(profile?.offline_enforcement?.os_network_enforced),
      outbound_socket_guard: Boolean(profile?.offline_enforcement?.outbound_socket_guard),
    },
    storage_security: {
      database_encrypted: Boolean(storage.database_encrypted),
      managed_files_encrypted: Boolean(storage.managed_files_encrypted),
      managed_backups_encrypted: Boolean(storage.managed_backups_encrypted),
      persistent_logs_encrypted: Boolean(storage.persistent_logs_encrypted),
      key_protection: storage.key_protection || "unknown",
    },
    recovery_readiness: {
      ready: Boolean(readiness.ready),
      configured: Boolean(readiness.configured),
      destination_available: Boolean(readiness.destination_available),
      recovery_kit_present: Boolean(readiness.recovery_kit_present),
      external_backup_present: Boolean(readiness.external_backup_present),
      acknowledged: Boolean(readiness.acknowledged),
    },
    events: { total: eventHistory.length, counts: eventCounts, history: eventHistory },
  };
}

async function copyText(value) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const area = document.createElement("textarea");
  area.value = value;
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.select();
  document.execCommand("copy");
  area.remove();
}
