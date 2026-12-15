import { useCallback, useEffect, useMemo, useState } from "react";
import { useApiClient } from "./useApiClient.js";
import { useAppData } from "./useAppData.js";
import { useFileUploads } from "./useFileUploads.js";
import { usePersistentState } from "./usePersistentState.js";
import { usePeopleController } from "./usePeopleController.js";
import { useQueueController } from "./useQueueController.js";
import { useRecognizeController } from "./useRecognizeController.js";
import { useRecoveryController } from "./useRecoveryController.js";
import { createWorldReader } from "../utils/worldRequests.js";
import { useWorldController } from "./useWorldController.js";

export function useSentriFaceController({ capabilities = [], queueLicensed = false } = {}) {
  const [activeView, setActiveView] = usePersistentState("sentriface.activeView", "recognize");
  const api = useApiClient();
  const { apiGet } = api;
  const find = useCallback((query, signal) => apiGet(`/api/find?q=${encodeURIComponent(query)}`, {
    signal, silent: true, timeoutMs: 8000,
  }), [apiGet]);
  const canAdd = capabilities.includes("add");
  const uploads = useFileUploads(api);
  const appData = useAppData({ activeView, capabilities, libraryAvailable: queueLicensed, ...api });
  const [worldMode, setWorldMode] = useState("explore");
  const worldApiGet = useMemo(() => createWorldReader(api.apiGet), [api.apiGet]);
  const world = useWorldController({ activeView: worldMode === "current" ? activeView : null, apiGet: worldApiGet });
  const people = usePeopleController({
    activeView,
    ...api,
    uploadFile: uploads.uploadFile,
    loadPeople: appData.loadPeople,
    loadDeletedFaces: appData.loadDeletedFaces,
    onWorldMutation: async (mutation) => {
      world.actions.invalidateWorld(mutation);
      await appData.reconcileDomainReads();
    },
  });
  const recognize = useRecognizeController({
    canReview: canAdd,
    ...api,
    ...uploads,
    loadPeople: appData.loadPeople,
    onExistingPersonEnrolled: async (personId) => {
      await people.actions.refreshPeopleProfile(personId);
      setActiveView("people");
    },
    onGraphMutation: people.actions.invalidatePersonGraph,
  });
  const needsRecognitionPeople = activeView === "recognize" && Boolean(
    recognize.state.recognition?.faces?.length || recognize.state.recognitionCompletion
  );
  useEffect(() => {
    if (needsRecognitionPeople) appData.ensurePeople()?.catch(error => console.error(error));
  }, [needsRecognitionPeople, appData.ensurePeople]);
  const queue = useQueueController({
    canEdit: canAdd,
    enabled: canAdd && queueLicensed && activeView === "queue",
    countEnabled: canAdd && queueLicensed,
    ...api,
    ...uploads,
    loadPeople: appData.loadPeople,
    onGraphMutation: people.actions.invalidatePersonGraph,
  });
  const recovery = useRecoveryController({
    enabled: capabilities.includes("recovery"),
    ...api,
  });

  return {
    state: {
      activeView,
      worldMode,
      profile: appData.profile,
      connectionError: appData.connectionError,
      refreshing: appData.refreshing,
      people: appData.people,
      archivedPeople: appData.archivedPeople,
      peopleReadModel: appData.peopleReadModel,
      peopleCounts: appData.peopleCounts,
      deletedFaces: appData.deletedFaces,
      events: appData.events,
      encounters: appData.encounters,
      encounterDetail: appData.encounterDetail,
      backups: appData.backups,
      lastDataChange: appData.lastDataChange,
      backupModalOpen: appData.backupModalOpen,
      backupsLoaded: appData.backupsLoaded,
      backupCreating: appData.backupCreating,
      backupImporting: appData.backupImporting,
      backupRestoring: appData.backupRestoring,
      restoreBackupSelection: appData.restoreBackupSelection,
      duplicateImport: appData.duplicateImport,
      backupDeleteTarget: appData.backupDeleteTarget,
      ...recognize.state,
      ...queue.state,
      ...people.state,
      ...world.state,
      recovery: recovery.state,
    },
    refs: { ...recognize.refs },
    actions: {
      setActiveView,
      setWorldMode,
      find,
      worldApiGet,
      refreshAll: appData.refreshAll,
      reloadAppData: () => Promise.all([appData.reloadAppData(), queue.actions.refreshQueueCount()]),
      configureRecovery: appData.configureRecovery,
      loadPeople: appData.loadPeople,
      loadEvents: appData.loadEvents,
      queryEncounters: appData.queryEncounters,
      loadEncounters: appData.loadEncounters,
      loadEncounterDetail: appData.loadEncounterDetail,
      closeEncounterDetail: appData.closeEncounterDetail,
      correctEncounter: async (detail, changes) => {
        const subject = changes.event_details ? "Event details" : changes.participant_correction ? "Participants" : "Relations";
        let result;
        try {
          result = await api.apiPost("/api/encounter-correct", { observation_id: detail.observation_id, expected_revision: detail.revision, ...changes }, { silent: true });
        } catch (error) {
          if (error?.status !== 401) {
            api.showToast(error?.message || "The correction was not saved.", "red", { title: `${subject} not corrected` });
          }
          throw error;
        }
        api.showToast("The correction was saved and added to the Event history.", "teal", { title: `${subject} corrected` });
        await people.actions.invalidatePersonGraph(result);
        return result;
      },
      notifyNoCorrectionChanges: () => api.showToast("Nothing was changed, so no correction was saved.", "gray", { title: "No changes to save" }),
      prepareEncounterMedia: (detail, files, jobId) => queue.actions.scanQueueFiles(files, {
        targetObservationId: detail.observation_id, expectedRevision: detail.revision, previewAttachment: true, jobId,
      }),
      reviewEncounterMedia: async (sessionId) => {
        await queue.actions.selectQueueSession(sessionId);
        setActiveView("queue");
      },
      loadDeletedFaces: appData.loadDeletedFaces,
      loadBackups: appData.loadBackups,
      requestBackup: appData.requestBackup,
      cancelBackup: appData.cancelBackup,
      createBackup: appData.createBackup,
      deleteBackup: appData.deleteBackup,
      requestDeleteBackup: appData.requestDeleteBackup,
      cancelDeleteBackup: appData.cancelDeleteBackup,
      importBackup: appData.importBackup,
      cancelDuplicateImport: appData.cancelDuplicateImport,
      confirmDuplicateImport: appData.confirmDuplicateImport,
      downloadBackup: appData.downloadBackup,
      downloadSupportPackage: appData.downloadSupportPackage,
      requestRestoreBackup: appData.requestRestoreBackup,
      cancelRestoreBackup: appData.cancelRestoreBackup,
      restoreBackup: appData.restoreBackup,
      ...recognize.actions,
      ...queue.actions,
      ...people.actions,
      ...world.actions,
      recovery: recovery.actions,
      guarded: api.guarded,
    },
  };
}
