import { recoveryAttentionText, recoveryStatusText } from "../recoveryStatus.js";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  ActionIcon,
  Button,
  Group,
  Menu,
  Modal,
  PasswordInput,
  Select,
  Stack,
  Text,
  TextInput,
} from "@mantine/core";
import {
  IconAlertTriangle,
  IconCheck,
  IconCircleCheck,
  IconClock,
  IconCopy,
  IconCpu,
  IconDatabase,
  IconDots,
  IconDownload,
  IconHelpCircle,
  IconKey,
  IconRestore,
  IconSearch,
  IconSettings,
  IconShieldCheck,
  IconTrash,
  IconUpload,
  IconUsers,
} from "@tabler/icons-react";
import { backupLabel, formatSystemDate, formatSystemTime } from "../utils.js";
import { LEVEL_LABELS, activityActor, activityDetails, activityLevel, activitySearchText, activityTitle, displayActivity } from "../utils/activityLog.js";
import { roleSummary } from "../utils/roles.js";
import { SfEmpty, SfNote, SfPageHead, SfRow, SfRows, SfSection, SfSheetSub, SfStatusLine, SfTag } from "../components/R4Layout.jsx";
import { AccountsPanel } from "./AccountsPanel.jsx";
import { AboutSupportPanel } from "./AboutSupportPanel.jsx";
import { MachineProfilePanel } from "./MachineProfilePanel.jsx";
import { afterMenuReturnsFocus } from "../utils/menuFocus.js";
import { LicensePanel } from "./LicensePanel.jsx";
import { RecoveryPanel } from "./RecoveryPanel.jsx";
import { PersonalSettingsPanel } from "./PersonalSettingsPanel.jsx";

const ALL_SECTIONS = 8;

export function DebugView({
  capabilities = [],
  currentUser,
  onChangePassword,
  onLock,
  licenseRestricted = false,
  profile,
  onRefreshProfile,
  onConfigureRecovery,
  events = [],
  backups = [],
  backupsLoaded = true,
  backupCreating = false,
  backupImporting = false,
  onRefresh,
  onCreateBackup,
  onDeleteBackup,
  onImportBackup,
  onDownloadBackup,
  onRestoreBackup,
  onExportSupportPackage,
  recovery,
  recoveryActions,
  license,
}) {
  const capabilitySet = useMemo(() => new Set(capabilities), [capabilities]);
  const canSeeLicense = capabilitySet.has("backups") || capabilitySet.has("technical") || capabilitySet.has("license_administer");
  const safetyCopyAttention = Boolean(profile && !profile.recovery_readiness?.ready);
  const navItems = useMemo(() => [
    { key: "general", label: "General", icon: IconSettings },
    canSeeLicense ? { key: "license", label: "License & activation", icon: IconKey } : null,
    capabilitySet.has("backups") ? { key: "database", label: "Backups & restore", icon: IconDatabase } : null,
    capabilitySet.has("administer") ? { key: "accounts", label: "User accounts", icon: IconUsers } : null,
    capabilitySet.has("recovery") ? { key: "integrity", label: "Integrity & recovery", icon: IconShieldCheck } : null,
    capabilitySet.has("technical") ? { key: "profile", label: "System details", icon: IconCpu, attention: safetyCopyAttention } : null,
    capabilitySet.has("technical") ? { key: "events", label: "Activity log", icon: IconClock } : null,
    { key: "about", label: "About & support", icon: IconHelpCircle },
  ].filter(Boolean), [canSeeLicense, capabilitySet, safetyCopyAttention]);
  const [section, setSection] = useState((licenseRestricted || license?.justActivated) && canSeeLicense ? "license" : "general");
  const [paused, setPaused] = useState(false);
  const [cleared, setCleared] = useState(false);
  const [snapshot, setSnapshot] = useState(events);
  const [query, setQuery] = useState("");
  const [levelFilter, setLevelFilter] = useState("all");
  const [eventFilter, setEventFilter] = useState("all");
  const [timeFilter, setTimeFilter] = useState("all");
  const [pageSize, setPageSize] = useState("25");
  const [page, setPage] = useState(1);

  useEffect(() => {
    if (!navItems.some((item) => item.key === section)) setSection("general");
  }, [navItems, section]);

  useEffect(() => {
    if (licenseRestricted && canSeeLicense) setSection("license");
  }, [licenseRestricted, canSeeLicense]);

  useEffect(() => {
    if (!paused && !cleared) setSnapshot(events);
  }, [cleared, events, paused]);

  const normalizedEvents = useMemo(
    () => snapshot.map(normalizeEvent).sort(compareEventsNewestFirst),
    [snapshot],
  );
  const eventTypes = useMemo(() => {
    const titles = new Map();
    normalizedEvents.forEach((event) => titles.set(event.event, event.title));
    return [...titles].sort((left, right) => left[1].localeCompare(right[1]));
  }, [normalizedEvents]);
  const summary = useMemo(() => summarizeEvents(normalizedEvents), [normalizedEvents]);
  const filteredEvents = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return normalizedEvents.filter((event) => {
      if (levelFilter !== "all" && event.level !== levelFilter) return false;
      if (eventFilter !== "all" && event.event !== eventFilter) return false;
      if (!matchesTimeFilter(event, timeFilter)) return false;
      return !normalizedQuery || event.search.includes(normalizedQuery);
    });
  }, [eventFilter, levelFilter, normalizedEvents, query, timeFilter]);
  const size = Number(pageSize) || 25;
  const totalPages = Math.max(1, Math.ceil(filteredEvents.length / size));
  const pageEvents = filteredEvents.slice((page - 1) * size, page * size);

  useEffect(() => {
    setPage(1);
  }, [eventFilter, levelFilter, pageSize, query, timeFilter]);

  useEffect(() => {
    if (page > totalPages) setPage(totalPages);
  }, [page, totalPages]);

  const refreshEvents = async () => {
    setCleared(false);
    setPaused(false);
    await onRefresh();
  };

  const clearEvents = () => {
    setCleared(true);
    setSnapshot([]);
    setPage(1);
  };

  const exportEvents = () => {
    const blob = new Blob([filteredEvents.map((event) => event.raw).join("\n")], { type: "application/jsonl" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `sentriface-events-${new Date().toISOString().replace(/[:.]/g, "-")}.jsonl`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const current = navItems.find((item) => item.key === section) || navItems[0];
  const roleNames = roleSummary(currentUser?.roles);

  return (
    <div className="debug-workspace settings-workspace sf-settings">
      <nav aria-label="Settings sections" className="settings-navigation sf-snav">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.key}
              type="button"
              className="sf-nav-item"
              aria-current={section === item.key ? "page" : undefined}
              aria-describedby={item.attention ? "sf-nav-attention" : undefined}
              onClick={() => setSection(item.key)}
            >
              <Icon size={16} stroke={1.6} aria-hidden="true" />
              <span>{item.label}</span>
              {item.attention ? <IconAlertTriangle size={13} className="sf-nav-attention" aria-hidden="true" /> : null}
            </button>
          );
        })}
        {safetyCopyAttention ? <span id="sf-nav-attention" className="sr-only">The safety copy needs attention</span> : null}
        {navItems.length < ALL_SECTIONS && roleNames ? (
          <p className="sf-cap sf-snav-note">Some settings are only shown to other roles. You are signed in as {roleNames}.</p>
        ) : null}
      </nav>
      <section className="sf-pane debug-main" aria-label={current?.label}>
        <div className="sf-page settings-page">
          {licenseRestricted && section === "license" && canSeeLicense ? null : <SfPageHead title={current?.label} />}
          {licenseRestricted && !canSeeLicense && (
            <SfNote tone="warn" role="alert"><b>Activation required. </b>Ask an Administrator to activate SentriFace before you open your library.</SfNote>
          )}
          {section === "general" ? (
            <PersonalSettingsPanel user={currentUser} onChangePassword={onChangePassword} onLock={onLock} />
          ) : section === "license" ? (
            <LicensePanel license={license} canActivate={capabilitySet.has("license_administer")} />
          ) : section === "about" ? (
            <AboutSupportPanel profile={profile} events={events} onExportSupportPackage={onExportSupportPackage} canSupport={capabilitySet.has("technical")} />
          ) : section === "events" ? (
            <EventsLogPanel
              events={pageEvents}
              eventTypes={eventTypes}
              summary={summary}
              filteredCount={filteredEvents.length}
              totalCount={normalizedEvents.length}
              cleared={cleared}
              page={page}
              totalPages={totalPages}
              pageSize={pageSize}
              query={query}
              levelFilter={levelFilter}
              eventFilter={eventFilter}
              timeFilter={timeFilter}
              paused={paused}
              onQuery={setQuery}
              onLevelFilter={setLevelFilter}
              onEventFilter={setEventFilter}
              onTimeFilter={setTimeFilter}
              onPageSize={setPageSize}
              onPage={setPage}
              onPause={() => setPaused((value) => !value)}
              onClear={clearEvents}
              onExport={exportEvents}
              onRefresh={refreshEvents}
            />
          ) : section === "profile" ? (
            <MachineProfilePanel profile={profile} onRefresh={onRefreshProfile} onConfigureRecovery={onConfigureRecovery} canConfigureRecovery={capabilitySet.has("recovery")} />
          ) : section === "accounts" ? (
            <AccountsPanel currentUser={currentUser} />
          ) : section === "integrity" ? (
            <RecoveryPanel state={recovery} actions={recoveryActions} />
          ) : (
            <DatabaseBackupsPanel
              backups={backups}
              loaded={backupsLoaded}
              managedRecovery={profile?.managed_recovery}
              creating={backupCreating}
              importing={backupImporting}
              onCreate={onCreateBackup}
              onDelete={onDeleteBackup}
              onImport={onImportBackup}
              onDownload={onDownloadBackup}
              onRestore={onRestoreBackup}
              canImport={capabilitySet.has("database_restore")}
              canRestore={capabilitySet.has("database_restore")}
              canDelete={capabilitySet.has("backup_delete")}
              onSafetyCopy={capabilitySet.has("technical") ? () => setSection("profile") : null}
            />
          )}
        </div>
      </section>
    </div>
  );
}

const LEVEL_TONES = { error: "crit", warning: "warn", success: "pos" };

function EventsLogPanel({
  events,
  eventTypes,
  summary,
  filteredCount,
  totalCount,
  cleared,
  page,
  totalPages,
  pageSize,
  query,
  levelFilter,
  eventFilter,
  timeFilter,
  paused,
  onQuery,
  onLevelFilter,
  onEventFilter,
  onTimeFilter,
  onPageSize,
  onPage,
  onPause,
  onClear,
  onExport,
  onRefresh,
}) {
  const [detail, setDetail] = useState(null);
  const filtersActive = Boolean(query || levelFilter !== "all" || eventFilter !== "all" || timeFilter !== "all");
  const clearFilters = () => {
    onQuery("");
    onLevelFilter("all");
    onEventFilter("all");
    onTimeFilter("all");
  };
  return (
    <div className="sf-activity">
      <div className="sf-actbar">
        <div className="sf-actsum" role="status" aria-label="Log summary">
          <span><b>{summary.total.toLocaleString()}</b> Total</span>
          <span data-tone={summary.error ? "crit" : undefined}><b>{summary.error}</b> Errors</span>
          <span data-tone={summary.warning ? "warn" : undefined}><b>{summary.warning}</b> Warnings</span>
          <span><b>{summary.info + summary.success}</b> Info</span>
          {paused ? <SfTag tone="warn">Live updates paused</SfTag> : null}
        </div>
        <Group gap={6}>
          <Button size="xs" variant="default" aria-pressed={paused} onClick={onPause}>{paused ? "Resume" : "Pause"}</Button>
          <Button size="xs" variant="default" onClick={onClear}>Clear view</Button>
          <Button size="xs" variant="default" leftSection={<IconDownload size={14} />} onClick={onExport}>Export…</Button>
          <Button size="xs" variant="default" onClick={onRefresh}>Refresh</Button>
        </Group>
      </div>
      <div className="sf-actfilters">
        <TextInput
          aria-label="Search activity"
          value={query}
          onChange={(event) => onQuery(event.currentTarget.value)}
          placeholder="Search activity"
          leftSection={<IconSearch size={14} />}
          className="sf-actsearch"
        />
        <Select aria-label="Level" value={levelFilter} onChange={(value) => onLevelFilter(value || "all")} allowDeselect={false} data={[
          { value: "all", label: "All levels" },
          { value: "info", label: "Info" },
          { value: "success", label: "Success" },
          { value: "warning", label: "Warning" },
          { value: "error", label: "Error" },
        ]} className="sf-actselect" />
        <Select
          aria-label="Event type"
          value={eventFilter}
          onChange={(value) => onEventFilter(value || "all")}
          allowDeselect={false}
          data={[{ value: "all", label: "All events" }, ...eventTypes.map(([value, label]) => ({ value, label }))]}
          className="sf-actselect"
        />
        <Select aria-label="Time range" value={timeFilter} onChange={(value) => onTimeFilter(value || "all")} allowDeselect={false} data={[
          { value: "all", label: "All time" },
          { value: "hour", label: "Last hour" },
          { value: "day", label: "Last 24 hours" },
        ]} className="sf-actselect" />
        {filtersActive ? <Button size="xs" variant="subtle" color="gray" onClick={clearFilters}>Clear filters</Button> : null}
        <span className="sf-grow" />
        <span className="sf-cap num">{filteredCount.toLocaleString()} of {totalCount.toLocaleString()} shown</span>
      </div>
      {events.length ? (
        <div className="sf-table-wrap">
          <table className="sf-list debug-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Level</th>
                <th>Who</th>
                <th>What</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr
                  key={event.key}
                  className="click"
                  tabIndex={0}
                  aria-label={`${event.title}, ${event.whenLabel}. Show details`}
                  onClick={() => setDetail(event)}
                  onKeyDown={(keyEvent) => { if (keyEvent.key === "Enter" || keyEvent.key === " ") { keyEvent.preventDefault(); setDetail(event); } }}
                >
                  <td className="num nowrap">{event.whenLabel}</td>
                  <td><SfTag tone={LEVEL_TONES[event.level]}>{LEVEL_LABELS[event.level] || "Info"}</SfTag></td>
                  <td>{event.who}</td>
                  <td className="strong">{event.title}</td>
                  <td className="sf-muted">{event.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="sf-card">
          <SfEmpty icon={IconSearch} title={cleared ? "View cleared" : totalCount ? "Nothing matches" : "No activity yet"}>
            {cleared ? "Choose Refresh to read the log again." : totalCount ? "Try a different search or filter." : "Activity in this session appears here."}
          </SfEmpty>
        </div>
      )}
      <div className="sf-actfoot">
        <span className="sf-cap sf-grow">Recent activity from this session, up to 80 entries. This list cannot be edited.</span>
        <span className="sf-cap">Show</span>
        <Select aria-label="Rows per page" size="xs" w={76} value={pageSize} onChange={(value) => onPageSize(value || "25")} allowDeselect={false} data={["10", "25", "50"]} />
        <Button size="xs" variant="default" disabled={page <= 1} onClick={() => onPage(Math.max(1, page - 1))} aria-label="Previous page">Previous</Button>
        <span className="sf-cap num" aria-live="polite">Page {page} of {totalPages}</span>
        <Button size="xs" variant="default" disabled={page >= totalPages} onClick={() => onPage(Math.min(totalPages, page + 1))} aria-label="Next page">Next</Button>
      </div>
      <ActivityDetail entry={detail} onClose={() => setDetail(null)} />
    </div>
  );
}

function ActivityDetail({ entry, onClose }) {
  const [copied, setCopied] = useState(false);
  useEffect(() => setCopied(false), [entry]);
  const copyReference = async () => {
    if (!entry) return;
    try {
      await navigator.clipboard.writeText(entry.reference);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };
  return (
    <Modal opened={Boolean(entry)} onClose={onClose} centered size={560}
      title={entry?.title}>
      {entry ? (
        <Stack gap={12}>
          <SfSheetSub>{entry.whenLabel} · {entry.who}</SfSheetSub>
          <div className="sf-facts">
            <div><div className="sf-facts-l">Level</div><div>{LEVEL_LABELS[entry.level]}</div></div>
            <div><div className="sf-facts-l">Event</div><div>{entry.title}</div></div>
            <div><div className="sf-facts-l">Who</div><div>{entry.who}</div></div>
          </div>
          <Text size="sm">{entry.details || "No further details."}</Text>
          <details className="settings-disclosure">
            <summary>Technical details</summary>
            <pre className="sf-raw">{JSON.stringify(entry.record, null, 2)}</pre>
          </details>
          <Group justify="flex-end" gap={8}>
            <Button variant="default" leftSection={copied ? <IconCheck size={14} /> : <IconCopy size={14} />} onClick={copyReference}>
              {copied ? "Reference copied" : "Copy reference for support"}
            </Button>
            <Button onClick={onClose}>Done</Button>
          </Group>
        </Stack>
      ) : null}
    </Modal>
  );
}

function DatabaseBackupsPanel({
  backups,
  loaded = true,
  managedRecovery,
  creating,
  importing,
  onCreate,
  onDelete,
  onImport,
  onDownload,
  onRestore,
  canImport = false,
  canRestore = false,
  canDelete = false,
  onSafetyCopy,
}) {
  const latest = backups[0] || null;
  const importInputRef = useRef(null);
  const [exportBackup, setExportBackup] = useState(null);
  const [encryptedImport, setEncryptedImport] = useState(null);
  const [passphrase, setPassphrase] = useState("");
  const [passphraseConfirmation, setPassphraseConfirmation] = useState("");
  const [securityBusy, setSecurityBusy] = useState(false);
  const isExport = Boolean(exportBackup);
  const closeSecurityDialog = () => {
    if (securityBusy) return;
    setExportBackup(null);
    setEncryptedImport(null);
    setPassphrase("");
    setPassphraseConfirmation("");
  };
  const confirmSecureBackup = async () => {
    if (passphrase.length < 12 || (isExport && passphrase !== passphraseConfirmation)) return;
    setSecurityBusy(true);
    try {
      if (isExport) await onDownload(exportBackup.backup_id, passphrase);
      else await onImport(encryptedImport, passphrase);
      setExportBackup(null);
      setEncryptedImport(null);
      setPassphrase("");
      setPassphraseConfirmation("");
    } catch (error) {
      console.error(error);
    } finally {
      setSecurityBusy(false);
    }
  };
  // Issue #122 review: a verified, complete copy can still be blocked from restore by its integrity
  // report; the summary must agree with the row's disabled Restore action.
  const latestUsable = latest && latest.verified && latest.complete && latest.restorable !== false;
  return (
    <div className="sf-backups">
      {!loaded ? (
        <SfStatusLine tone="neutral" icon={IconDatabase} title="Reading backups…">Checking the backups kept on this computer.</SfStatusLine>
      ) : latest ? (
        <SfStatusLine tone={latestUsable ? "ok" : "warn"} icon={latestUsable ? IconCheck : IconAlertTriangle} title={`Last backup ${formatDate(latest.created_at)} at ${formatTime(latest.created_at)}`}>
          {latestUsable
            ? "Verified. Backups keep your people, photos and face data together in one restorable file on this computer."
            : latest.complete && latest.verified ? "This backup cannot be restored because its integrity check found a problem. Check Integrity & recovery, then create a new backup."
              : latest.complete ? "This backup did not pass verification. Create a new backup." : `${latest.missing_file_count || 0} files are missing from this backup. Create a new backup.`}
        </SfStatusLine>
      ) : (
        <SfStatusLine tone="warn" icon={IconDatabase} title="No backup yet">Create your first backup.</SfStatusLine>
      )}
      {loaded && managedRecovery ? (
        <p className="sf-cap sf-backups-lead" role="status">
          Recoverability: {recoveryStatusText(managedRecovery.recoverability)}
          {recoveryAttentionText(managedRecovery.automatic_cleanup_status) ? <><br />{recoveryAttentionText(managedRecovery.automatic_cleanup_status)}</> : null}
        </p>
      ) : null}
      {onSafetyCopy ? (
        <p className="sf-cap sf-backups-lead">
          Automatic copies to a separate drive are a different feature:{" "}
          <button type="button" className="sf-link" onClick={onSafetyCopy}>Safety copy, in System details</button>.
        </p>
      ) : null}
      <SfSection title="Create" headingId="backups-create">
        <SfRows>
          <SfRow title="Create a backup now" description="A complete, encrypted copy of every person, Event, photo and setting.">
            <Button leftSection={creating ? null : <IconDatabase size={14} />} loading={creating} disabled={importing} onClick={onCreate}>
              {creating ? "Creating…" : "Create Backup"}
            </Button>
          </SfRow>
          <SfRow title="Automatic backups" description="A backup is made automatically before archiving or deleting a person, removing or erasing a face, restoring, and upgrading SentriFace data." />
          <SfRow title="Import a backup file" description={canImport ? "Use an encrypted backup exported from this or another SentriFace computer. You will need its passphrase." : "Importing a backup needs an Administrator."}>
            <input
              ref={importInputRef}
              type="file"
              accept=".sfbackup.enc,application/octet-stream"
              hidden
              onChange={(event) => {
                const file = event.currentTarget.files?.[0];
                event.currentTarget.value = "";
                if (file?.name.toLowerCase().endsWith(".sfbackup.enc")) {
                  setEncryptedImport(file);
                  setPassphrase("");
                } else if (file) onImport(file);
              }}
            />
            <Button
              variant="default"
              leftSection={<IconUpload size={14} />}
              loading={importing}
              disabled={creating || !canImport}
              onClick={() => importInputRef.current?.click()}
            >
              {importing ? "Verifying…" : "Import backup…"}
            </Button>
          </SfRow>
        </SfRows>
      </SfSection>

      <SfSection title={loaded ? `Backups (${backups.length})` : "Backups"} headingId="backups-list">
        {backups.length ? (
          <div className="sf-table-wrap">
            <table className="sf-list database-backup-table">
              <thead>
                <tr>
                  <th>Made</th>
                  <th>Why</th>
                  <th>Size</th>
                  <th>Checked</th>
                  <th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {backups.map((backup) => {
                  const when = `${formatDate(backup.created_at)} · ${formatTime(backup.created_at)}`;
                  const status = backupStatus(backup);
                  return (
                    <tr key={backup.backup_id}>
                      <td className="strong nowrap num">{when}</td>
                      <td>
                        <span>{backupLabel(backup)}</span>
                        {backup.imported_from_backup_id ? <SfTag tone="outline" className="sf-inline-tag" title={`Originally made ${formatDateTime(backup.created_at)}`}>Imported</SfTag> : null}
                        <div className="sf-cap">
                          {backup.people_count.toLocaleString()} people · {backup.embedding_count.toLocaleString()} face records{backup.imported_at ? ` · imported ${formatDateTime(backup.imported_at)}` : ""}
                        </div>
                      </td>
                      <td className="num nowrap">{formatBytes(backup.size_bytes)}</td>
                      <td><SfTag tone={status.tone} icon={status.icon}>{status.label}</SfTag></td>
                      <td className="end">
                        <Menu position="bottom-end" withinPortal shadow="md" returnFocus>
                          <Menu.Target>
                            <ActionIcon variant="subtle" color="gray" aria-label={`Actions for the backup made ${when}`}><IconDots size={16} /></ActionIcon>
                          </Menu.Target>
                          <Menu.Dropdown>
                            <Menu.Item
                              leftSection={<IconDownload size={14} />}
                              disabled={!backup.portable}
                              onClick={() => afterMenuReturnsFocus(() => { setExportBackup(backup); setPassphrase(""); setPassphraseConfirmation(""); })}
                              aria-label={`Download backup ${formatDateTime(backup.created_at)}`}
                            >
                              {backup.portable ? "Export…" : "Export unavailable for this older backup"}
                            </Menu.Item>
                            <Menu.Item
                              leftSection={<IconRestore size={14} />}
                              disabled={!canRestore || !backup.restorable || !backup.portable || !backup.verified}
                              rightSection={!canRestore ? <Text size="xs" c="dimmed">Administrator</Text> : null}
                              onClick={() => afterMenuReturnsFocus(() => onRestore(backup))}
                              aria-label={`Restore from Backup… ${formatDateTime(backup.created_at)}`}
                            >
                              Restore from this backup…
                            </Menu.Item>
                            <Menu.Item leftSection={<IconCopy size={14} />} onClick={() => navigator.clipboard?.writeText(backup.backup_id)}>
                              Copy reference for support
                            </Menu.Item>
                            <Menu.Divider />
                            <Menu.Item
                              color="red"
                              leftSection={<IconTrash size={14} />}
                              disabled={!canDelete}
                              rightSection={!canDelete ? <Text size="xs" c="dimmed">Custodian</Text> : null}
                              onClick={() => afterMenuReturnsFocus(() => onDelete(backup.backup_id))}
                              aria-label={`Delete backup ${formatDateTime(backup.created_at)}`}
                            >
                              Delete backup…
                            </Menu.Item>
                          </Menu.Dropdown>
                        </Menu>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="sf-card">
            <SfEmpty icon={IconDatabase} title={loaded ? "No backups yet" : "Reading backups…"}>
              {loaded ? "Backups you create, import or that SentriFace makes automatically appear here." : null}
            </SfEmpty>
          </div>
        )}
        {!canRestore ? <p className="sf-cap sf-section-foot">Restoring from a backup needs an Administrator.</p> : null}
      </SfSection>

      <Modal
        opened={Boolean(exportBackup || encryptedImport)}
        onClose={closeSecurityDialog}
        title={isExport ? "Export encrypted backup" : "Unlock encrypted backup"}
        centered
        size={520}
        closeOnClickOutside={!securityBusy}
        closeOnEscape={!securityBusy}
      >
        <Stack gap={12}>
          <Text size="sm" c="dimmed">
            {isExport
              ? `Backup made ${formatDate(exportBackup.created_at)} at ${formatTime(exportBackup.created_at)}. The exported file is encrypted with a passphrase you choose.`
              : "Enter the passphrase used when this backup was exported. It is used only for this import. Nothing is restored until you choose Restore."}
          </Text>
          {isExport ? (
            <SfNote tone="warn">If the passphrase is lost, the exported backup cannot be opened by anyone. Keep it apart from the file.</SfNote>
          ) : null}
          <PasswordInput
            label="Passphrase"
            description="At least 12 characters."
            inputWrapperOrder={["label", "input", "description", "error"]}
            value={passphrase}
            onChange={(event) => setPassphrase(event.currentTarget.value)}
            disabled={securityBusy}
            autoFocus
          />
          {isExport && (
            <PasswordInput
              label="Confirm passphrase"
              value={passphraseConfirmation}
              onChange={(event) => setPassphraseConfirmation(event.currentTarget.value)}
              error={passphraseConfirmation && passphrase !== passphraseConfirmation ? "Passphrases do not match" : undefined}
              disabled={securityBusy}
            />
          )}
          <Group justify="flex-end" gap={8}>
            <Button variant="default" onClick={closeSecurityDialog} disabled={securityBusy}>Cancel</Button>
            <Button
              onClick={confirmSecureBackup}
              loading={securityBusy}
              disabled={passphrase.length < 12 || (isExport && passphrase !== passphraseConfirmation)}
            >
              {isExport ? "Download encrypted backup" : "Unlock and import"}
            </Button>
          </Group>
        </Stack>
      </Modal>
    </div>
  );
}

function backupStatus(backup) {
  if (backup.restorable) return { tone: "pos", icon: IconCheck, label: "Restorable" };
  if (backup.complete) return { tone: "crit", icon: null, label: "Not restorable" };
  if (backup.portable) return { tone: "warn", icon: null, label: "Incomplete" };
  return { tone: undefined, icon: null, label: "Database only" };
}

function normalizeEvent(record, index) {
  const event = displayActivity(record);
  const eventName = String(event.event || event.type || "event");
  const level = activityLevel(event);
  const timestamp = event.timestamp || event.created_at || event.time || event.ts || "";
  const parsedTime = timestamp ? new Date(timestamp) : null;
  const valid = parsedTime && !Number.isNaN(parsedTime.getTime());
  const entry = {
    key: `${index}-${eventName}-${timestamp || JSON.stringify(event).slice(0, 40)}`,
    sourceIndex: index,
    event: eventName,
    title: activityTitle(eventName),
    who: activityActor(event),
    level,
    time: valid ? parsedTime : null,
    whenLabel: valid ? `${formatDate(timestamp)} · ${parsedTime.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false })}` : "Time unknown",
    details: activityDetails(event, (record) => (record.reason ? backupLabel({ reason: record.reason }) : "")),
    record: event,
    raw: JSON.stringify(event),
    reference: `SFE-LOG-${eventName}-${timestamp || index}`,
  };
  entry.search = activitySearchText(entry);
  return entry;
}

function compareEventsNewestFirst(left, right) {
  const leftTime = left.time?.getTime();
  const rightTime = right.time?.getTime();
  const leftHasTime = Number.isFinite(leftTime);
  const rightHasTime = Number.isFinite(rightTime);
  if (leftHasTime && rightHasTime && leftTime !== rightTime) return rightTime - leftTime;
  if (leftHasTime !== rightHasTime) return rightHasTime ? 1 : -1;
  return right.sourceIndex - left.sourceIndex;
}

function summarizeEvents(events) {
  return events.reduce((summary, event) => {
    summary.total += 1;
    summary[event.level] = (summary[event.level] || 0) + 1;
    return summary;
  }, { total: 0, error: 0, warning: 0, info: 0, success: 0 });
}

function matchesTimeFilter(event, filter) {
  if (filter === "all") return true;
  if (!event.time) return true;
  const age = Date.now() - event.time.getTime();
  if (filter === "hour") return age <= 60 * 60 * 1000;
  if (filter === "day") return age <= 24 * 60 * 60 * 1000;
  return true;
}

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 ** 3) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / 1024 ** 3).toFixed(1)} GB`;
}

const formatDate = formatSystemDate;
const formatTime = formatSystemTime;

function formatDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value || "-");
  return `${formatDate(value)} · ${formatTime(value)}`;
}
