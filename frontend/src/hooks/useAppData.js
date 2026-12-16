import { useCallback, useEffect, useRef, useState } from "react";

import { formatBackupDateTime, requirePersonContract } from "../utils.js";
import { useRecoveryVerification } from "./useRecoveryVerification.js";
import { SESSION_ENDED_CODES } from "./useApiClient.js";

export function useAppData({ activeView, capabilities = [], libraryAvailable, apiGet, apiPost, apiUpload, apiDownload, apiDelete, showToast }) {
  const canTechnical = capabilities.includes("technical");
  const canDestroy = capabilities.includes("destroy");
  const canBackups = capabilities.includes("backups");
  const canRecovery = capabilities.includes("recovery");
  const [profile, setProfile] = useState(null);
  const [connectionError, setConnectionError] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [people, setPeople] = useState([]);
  const [archivedPeople, setArchivedPeople] = useState([]);
  const [peopleReadModel, setPeopleReadModel] = useState({ statistics: {}, sort_orders: {} });
  const [peopleCounts, setPeopleCounts] = useState(null);
  const [deletedFaces, setDeletedFaces] = useState([]);
  const [events, setEvents] = useState([]);
  const [encounters, setEncounters] = useState({ events: [], next_cursor: null });
  const [encounterDetail, setEncounterDetail] = useState(null);
  const encounterDetailRef = useRef(encounterDetail);
  encounterDetailRef.current = encounterDetail;
  const encounterQueryRef = useRef({});
  const encounterRequestRef = useRef(0);
  const detailRequestRef = useRef(0);
  const [backups, setBackups] = useState([]);
  const [backupsLoaded, setBackupsLoaded] = useState(false);
  const [lastDataChange, setLastDataChange] = useState("");
  const [backupModalOpen, setBackupModalOpen] = useState(false);
  const [backupCreating, setBackupCreating] = useState(false);
  const [backupImporting, setBackupImporting] = useState(false);
  const [backupRestoring, setBackupRestoring] = useState(false);
  const [restoreBackupSelection, setRestoreBackupSelection] = useState(null);
  const [duplicateImport, setDuplicateImport] = useState(null);
  const [backupDeleteTarget, setBackupDeleteTarget] = useState(null);
  const backupInFlight = useRef(false);
  const restoreInFlight = useRef(false);
  const profileLoaded = useRef(false);
  const loadedViews = useRef(new Set());
  const peopleRequest = useRef(null);

  const loadProfile = useCallback(async (options = {}) => setProfile(await apiGet("/api/profile", options)), [apiGet]);
  useRecoveryVerification(
    activeView === "debug" && profile?.recovery?.automatic_backup_status === "verification-pending",
    async (active) => {
      const current = await apiGet("/api/profile", { silent: true });
      if (active()) setProfile((previous) => ({ ...previous, ...current }));
    },
  );
  const loadPeople = useCallback((options = {}) => {
    if (options.dedupe !== false && peopleRequest.current) return peopleRequest.current;
    const pending = apiGet("/api/persons", { ...options, dedupe: false }).then(payload => {
      if (peopleRequest.current !== pending) return peopleRequest.current ?? payload;
      const active = (payload.persons || []).map(requirePersonContract);
      const historical = (payload.archived_persons || []).map(requirePersonContract);
      setPeopleCounts(null);
      setPeople(active);
      setArchivedPeople(historical);
      setPeopleReadModel({
        contract_version: payload.contract_version,
        statistics: payload.statistics || {},
        sort_orders: payload.sort_orders || {},
      });
      loadedViews.current.add("people");
      return payload;
    }, error => {
      if (peopleRequest.current === pending) throw error;
      return peopleRequest.current;
    }).finally(() => {
      if (peopleRequest.current === pending) peopleRequest.current = null;
    });
    peopleRequest.current = pending;
    return pending;
  }, [apiGet]);
  const ensurePeople = useCallback(() => {
    if (!loadedViews.current.has("people")) return loadPeople();
  }, [loadPeople]);
  const loadEvents = useCallback(async (options = {}) => {
    if (!canTechnical) { setEvents([]); return { events: [] }; }
    const payload = await apiGet("/api/events", options);
    setEvents(payload.events || []);
    return payload;
  }, [apiGet, canTechnical]);
  const queryEncounters = useCallback(async (filters = {}, options = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value != null && value !== ""));
    return apiGet(`/api/encounters?${query.toString()}`, { ...options, dedupe: false });
  }, [apiGet]);
  const loadEncounters = useCallback(async (filters) => {
    const selected = filters ?? encounterQueryRef.current;
    const request = ++encounterRequestRef.current;
    const page = await queryEncounters({ ...selected, events_mode: "1" }, { silent: filters != null })
      .catch(error => {
        if (request === encounterRequestRef.current) throw error;
        return null;
      });
    if (request !== encounterRequestRef.current) return null;
    encounterQueryRef.current = { ...selected };
    setEncounters(page);
    loadedViews.current.add("encounters");
    return page;
  }, [queryEncounters]);
  const loadEncounterDetail = useCallback(async (observationId) => {
    const request = ++detailRequestRef.current;
    const detail = await apiGet(`/api/encounter?observation_id=${encodeURIComponent(observationId)}`, { dedupe: false });
    if (request !== detailRequestRef.current) return null;
    setEncounterDetail(detail);
    return detail;
  }, [apiGet]);
  const reconcileDomainReads = useCallback(async () => {
    // One mutation boundary for retained finalized reads. Never patch IDs/counts
    // from mutation payloads; replace with current backend projections.
    loadedViews.current.clear();
    const detailId = encounterDetailRef.current?.observation_id;
    await Promise.all([loadPeople({ dedupe: false }), loadEncounters(),
      ...(detailId ? [loadEncounterDetail(detailId)] : [])]);
  }, [loadPeople, loadEncounters, loadEncounterDetail]);

  const loadDeletedFaces = useCallback(async (options = {}) => {
    if (!canDestroy) { setDeletedFaces([]); return { deleted_faces: [] }; }
    const payload = await apiGet("/api/deleted-faces", options);
    setDeletedFaces(payload.deleted_faces || []);
    return payload;
  }, [apiGet, canDestroy]);
  const loadBackups = useCallback(async (options = {}) => {
    if (!canBackups) { setBackups([]); setLastDataChange(""); return { backups: [] }; }
    const payload = await apiGet("/api/backups", options);
    setBackups(payload.backups || []);
    setBackupsLoaded(true);
    setProfile((current) => ({ ...current, managed_recovery: payload.recovery }));
    setLastDataChange(payload.last_data_change || "");
    return payload;
  }, [apiGet, canBackups]);
  const refreshAll = useCallback(async (options = {}) => {
    if (!options.force) setConnectionError("");
    try {
      if (!profileLoaded.current || options.includeProfile) {
        await loadProfile(options);
        profileLoaded.current = true;
      }
      if (libraryAvailable) {
        // A page already contains authoritative Event rows, participant names
        // and counts. Publish it before loading optional portraits and pickers.
        if (activeView === "encounters" && (options.force || !loadedViews.current.has("encounters"))) {
          await loadEncounters();
        }
        if (["people", "queue", "encounters"].includes(activeView) || (options.force && loadedViews.current.has("people"))) {
          if (options.force || !loadedViews.current.has("people")) {
            await loadPeople(activeView === "encounters" ? { ...options, silent: true } : options);
          }
        } else if (options.force || (!loadedViews.current.has("counts") && !loadedViews.current.has("people"))) {
          const counts = await apiGet("/api/persons?view=counts", options);
          if (!loadedViews.current.has("people")) setPeopleCounts(counts);
          loadedViews.current.add("counts");
        }
        if (activeView === "people" && (options.force || !loadedViews.current.has("deleted-faces"))) {
          await loadDeletedFaces(options);
          loadedViews.current.add("deleted-faces");
        }
      }
      if (activeView === "debug" && (options.force || !loadedViews.current.has("debug"))) {
        await loadEvents(options);
        await loadBackups(options);
        loadedViews.current.add("debug");
      }
      setConnectionError("");
    } catch (error) {
      if (error?.status === 402) {
        setConnectionError("");
        return;
      } else if (!SESSION_ENDED_CODES.includes(error?.code)) {
        setConnectionError(error?.message || "SentriFace server is unavailable");
      }
      throw error;
    }
  }, [activeView, apiGet, libraryAvailable, loadProfile, loadPeople, loadDeletedFaces, loadEvents, loadBackups, loadEncounters]);

  const reloadAppData = useCallback(async () => {
    if (refreshing) return;
    setRefreshing(true);
    try {
      await refreshAll({ timeoutMs: 8_000, silent: true, includeProfile: true, force: true });
      showToast("App data refreshed", "teal", { id: "toolbar-refresh" });
    } finally {
      setRefreshing(false);
    }
  }, [refreshAll, refreshing, showToast]);

  useEffect(() => {
    refreshAll().catch((error) => console.error(error));
  }, [refreshAll]);

  useEffect(() => {
    const restored = window.sessionStorage.getItem("sentriface.restoreNotice");
    if (!restored) return;
    window.sessionStorage.removeItem("sentriface.restoreNotice");
    showToast(restored, "teal", {
      title: "Portable backup restored",
      autoClose: 8500,
    });
  }, [showToast]);

  const configureRecovery = async (selection_id) => {
    if (!canRecovery) return null;
    const result = await apiPost("/api/recovery/configure", { selection_id }, { silent: true });
    setProfile((current) => ({
      ...current,
      recovery: {
        configured: result.configured,
        destination: result.destination,
        destination_available: result.destination_available,
        destination_shares_data_drive: result.destination_shares_data_drive,
        recovery_kit_present: result.recovery_kit_present,
        last_external_backup: result.last_external_backup,
        last_external_backup_path: result.last_external_backup_path,
        external_backup_count: result.external_backup_count,
        external_retention_limit: result.external_retention_limit,
        recoverability: result.recoverability,
        recovery_code_pending: result.recovery_code_pending,
        automatic_backup_status: result.automatic_backup_status,
      },
      recovery_readiness: result.readiness || current?.recovery_readiness,
    }));
    showToast(
      result.automatic_backup_status === "verification-pending"
        ? "Safety copy set up. SentriFace is checking the first encrypted copy."
        : "Safety copy settings saved.",
      "teal",
    );
    return result;
  };
  const requestBackup = () => {
    if (!backupCreating) setBackupModalOpen(true);
  };

  const cancelBackup = () => {
    if (!backupCreating) setBackupModalOpen(false);
  };

  const createBackup = async () => {
    if (backupInFlight.current) return;
    backupInFlight.current = true;
    setBackupCreating(true);
    try {
      const payload = await apiPost("/api/backups", {});
      const backup = payload.backup;
      await loadBackups({ silent: true, dedupe: false }).catch(() => {});
      setBackupModalOpen(false);
      showToast(
        `${formatBackupDateTime(backup.created_at)} · ${formatBytes(backup.size_bytes)} · ${backup.file_count || 0} referenced file${backup.file_count === 1 ? "" : "s"}`,
        "teal",
        {
          title: backup.complete ? "Portable backup created" : "Backup created with missing files",
          autoClose: 7500,
        },
      );
    } catch (error) {
      error.message = error.message || "Portable backup could not be created.";
      throw error;
    } finally {
      backupInFlight.current = false;
      setBackupCreating(false);
    }
  };

  const requestDeleteBackup = (backupId) => {
    const backup = backups.find((item) => item.backup_id === backupId);
    if (!backup) return;
    setBackupDeleteTarget(backup);
    const query = new URLSearchParams({ excluding: backupId });
    apiGet(`/api/backups?${query}`, { silent: true }).then(({ recovery }) => {
      setBackupDeleteTarget((current) => current?.backup_id === backupId
        ? { ...current, remainingRecovery: recovery?.recoverability }
        : current);
    }).catch(() => {});
  };

  const deleteBackup = async () => {
    const backupId = backupDeleteTarget?.backup_id;
    if (!backupId) return;
    const query = new URLSearchParams({ confirm: backupId });
    await apiDelete(`/api/backups/${encodeURIComponent(backupId)}?${query}`);
    await loadBackups({ silent: true, dedupe: false }).catch(() => {});
    setBackupDeleteTarget(null);
    showToast("Portable backup deleted", "yellow");
  };

  const importBackup = async (file, passphrase = "", { allowDuplicate = false, approvedRemovals = [], retentionApproval = "" } = {}) => {
    if (!file || backupImporting) return;
    if (!/\.sfbackup\.enc$/i.test(String(file.name || ""))) {
      showToast("Choose a password-encrypted SentriFace .sfbackup.enc file.", "yellow", {
        title: "Invalid backup skipped",
      });
      return;
    }
    if (!Number.isFinite(file.size) || file.size <= 0 || file.size > 20_000_000_000) {
      showToast("The selected backup is empty or exceeds the 20 GB import limit.", "yellow", {
        title: "Invalid backup skipped",
      });
      return;
    }
    setBackupImporting(true);
    try {
      const query = new URLSearchParams({ filename: file.name });
      if (allowDuplicate) {
        query.set("allow_duplicate", "1");
        query.set("approved_removals", approvedRemovals.join(","));
        query.set("retention_approval", retentionApproval);
      }
      const payload = await apiUpload(
        `/api/backups/import?${query}`,
        file,
        {
          silent: true,
          timeoutMs: 30 * 60 * 1000,
          headers: file.name.toLowerCase().endsWith(".enc")
            ? { "X-SentriFace-Backup-Passphrase": encodePassphrase(passphrase) }
            : {},
        },
      );
      await loadBackups({ silent: true, dedupe: false }).catch(() => {});
      showToast(
        `${formatBytes(payload.backup.size_bytes)} · ${payload.backup.file_count || 0} referenced file${payload.backup.file_count === 1 ? "" : "s"}`,
        payload.backup.complete ? "teal" : "yellow",
        {
          title: payload.backup.complete
            ? "Portable backup imported and verified"
            : "Backup imported with missing historical files",
          autoClose: 8000,
        },
      );
      setDuplicateImport(null);
    } catch (error) {
      if (error.code === "backup_already_present") {
        setDuplicateImport({
          file,
          passphrase,
          existing: error.payload?.existing_backup || null,
          retentionRemoves: error.payload?.retention_removes || [],
          retentionLimit: error.payload?.retention_limit || 0,
          retentionApproval: error.payload?.retention_approval || "",
        });
        return;
      }
      showToast(error.message || "Portable backup import failed.", "red", {
        title: "Backup was not imported",
        autoClose: 8000,
      });
      throw error;
    } finally {
      setBackupImporting(false);
    }
  };

  const downloadBackup = async (backupId, passphrase) => {
    if (!backupId) return;
    const { blob } = await apiDownload(
      `/api/backups/${encodeURIComponent(backupId)}/encrypted-download`,
      { passphrase },
      { silent: true },
    );
    const url = URL.createObjectURL(blob);
    try {
      const link = document.createElement("a");
      link.href = url;
      link.download = `${backupId}.sfbackup.enc`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      showToast("Encrypted backup exported", "teal", {
        title: "Keep the passphrase safe",
        autoClose: 6000,
      });
    } finally {
      URL.revokeObjectURL(url);
    }
  };

  const downloadSupportPackage = async () => {
    const { blob, contentDisposition } = await apiDownload(
      "/api/support-package",
      {},
      { silent: true },
    );
    const match = contentDisposition.match(/filename="?([^";]+)"?/i);
    const url = URL.createObjectURL(blob);
    try {
      const link = document.createElement("a");
      link.href = url;
      link.download = match?.[1] || `sentriface-support-${new Date().toISOString().replace(/[:.]/g, "-")}.zip`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      showToast("Support package exported", "teal");
      return true;
    } finally {
      URL.revokeObjectURL(url);
    }
  };

  const requestRestoreBackup = (backup) => {
    if (!backupRestoring && backup?.verified && backup?.portable && backup?.restorable) {
      setRestoreBackupSelection(backup);
    }
  };

  const cancelRestoreBackup = () => {
    if (!backupRestoring) setRestoreBackupSelection(null);
  };

  const restoreBackup = async () => {
    const backup = restoreBackupSelection;
    if (!backup || restoreInFlight.current) return;
    restoreInFlight.current = true;
    setBackupRestoring(true);
    try {
      await restoreBackupAndReload(apiPost, backup.backup_id);
    } catch (error) {
      error.message = error.message || "Restore failed.";
      throw error;
    } finally {
      restoreInFlight.current = false;
      setBackupRestoring(false);
    }
  };

  return {
    profile,
    connectionError,
    refreshing,
    people,
    archivedPeople,
    peopleReadModel,
    peopleCounts,
    ensurePeople,
    deletedFaces,
    events,
    encounters,
    encounterDetail,
    backups,
    lastDataChange,
    backupModalOpen,
    backupsLoaded,
    backupCreating,
    backupImporting,
    backupRestoring,
    restoreBackupSelection,
    duplicateImport,
    backupDeleteTarget,
    requestDeleteBackup,
    cancelDeleteBackup: () => setBackupDeleteTarget(null),
    cancelDuplicateImport: () => setDuplicateImport(null),
    confirmDuplicateImport: () => {
      if (!duplicateImport) return null;
      const { file, passphrase, retentionRemoves, retentionApproval } = duplicateImport;
      return importBackup(file, passphrase, {
        allowDuplicate: true,
        approvedRemovals: retentionRemoves.map((backup) => backup.backup_id),
        retentionApproval,
      });
    },
    loadPeople,
    loadEvents,
    queryEncounters,
    loadEncounters,
    loadEncounterDetail,
    closeEncounterDetail: () => { detailRequestRef.current++; setEncounterDetail(null); },
    reconcileDomainReads,
    loadDeletedFaces,
    loadBackups,
    refreshAll,
    reloadAppData,
    configureRecovery,
    requestBackup,
    cancelBackup,
    createBackup,
    deleteBackup,
    importBackup,
    downloadBackup,
    downloadSupportPackage,
    requestRestoreBackup,
    cancelRestoreBackup,
    restoreBackup,
  };
}

export async function restoreBackupAndReload(apiPost, backupId) {
  const payload = await apiPost("/api/backups/restore", {
    backup_id: backupId,
    operation_id: crypto.randomUUID(),
  });
  const result = payload.restore;
  window.sessionStorage.setItem(
    "sentriface.restoreNotice",
    `Restored ${result.restored_files} referenced file${result.restored_files === 1 ? "" : "s"}. A safety backup of the previous state was created automatically.`,
  );
  clearPersistedApplicationState();
  window.location.reload();
}

function clearPersistedApplicationState() {
  const keys = [];
  for (let index = 0; index < window.localStorage.length; index += 1) {
    const key = window.localStorage.key(index);
    if (key?.startsWith("sentriface.")) keys.push(key);
  }
  keys.forEach((key) => window.localStorage.removeItem(key));
}

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function encodePassphrase(value) {
  const bytes = new TextEncoder().encode(value);
  let binary = "";
  bytes.forEach((byte) => { binary += String.fromCharCode(byte); });
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
