import { useRankCountry } from "./useProductProfile.js";
import { useCallback, useEffect, useRef, useState } from "react";

import { NEW_PERSON_IMPORTANCE_OPTIONS } from "../constants.js";
import { currentDateTimeParts, droppedImageFiles, isNewPersonSuggestion, requirePersonContract } from "../utils.js";
import { reconcileQueueSelection } from "../reviewState.js";
import { eventFromApi, eventToApi } from "../eventDraft.js";
import {
  acquireDecision, awaitReadBack, createDecisionGuard, decisionBlocked, definitelyRejected,
  ownsDecision, pendingDecision, readBackReleases, releaseDecision,
} from "../queueDecisionGuard.js";
import { usePersistentState } from "./usePersistentState.js";
import { useFollowupDraft } from "./useFollowupDraft.js";

export function useQueueController({
  enabled = true,
  canEdit = true,
  countEnabled = false,
  apiDelete,
  apiGet,
  apiPost,
  loadPeople,
  notifySkippedInputs,
  prepareImageFiles,
  showToast,
  uploadFile,
  uploadFolder,
  onGraphMutation,
  onEncounterCompleted,
}) {
  const rankCountry = useRankCountry();
  const [queueSessions, setQueueSessions] = useState([]);
  const [recentReviews, setRecentReviews] = useState([]);
  const [queueCounts, setQueueCounts] = useState(null);
  const countGeneration = useRef(0);
  const refreshQueueCount = useCallback(async () => {
    const generation = ++countGeneration.current;
    if (!countEnabled) { setQueueCounts(null); return; }
    try {
      const result = await apiGet("/api/queue-sessions?view=count", { dedupe: false, silent: true });
      if (generation === countGeneration.current) setQueueCounts(result);
    } catch {
      if (generation === countGeneration.current) setQueueCounts(null);
    }
  }, [apiGet, countEnabled]);
  const [hintsBySession, setHintsBySession] = useState({});
  const [queueCompletion, setQueueCompletion] = useState(null);
  const [queueGroups, setQueueGroups] = useState([]);
  const [queueEncounterMedia, setQueueEncounterMedia] = useState([]);
  const [queueAttachment, setQueueAttachment] = useState(null);
  const [queueEncounterReviews, setQueueEncounterReviews] = useState([]);
  const [queueGrouping, setQueueGrouping] = useState(null);
  // A3: the batch whose groups and Events have both loaded. Until then the screen shows a loading
  // state instead of drawing conclusions from empty, not-yet-loaded collections.
  const [queueLoadedSessionId, setQueueLoadedSessionId] = useState("");
  const [queueLoadFailure, setQueueLoadFailure] = useState(null);
  useEffect(() => {
    void refreshQueueCount();
    return () => { ++countGeneration.current; };
  }, [refreshQueueCount, queueGroups, queueEncounterMedia, queueEncounterReviews, queueSessions]);
  const [encounterCompletionIds, setEncounterCompletionIds] = usePersistentState("sentriface.queue.completionIds", {});
  const [queueSessionId, setQueueSessionId] = usePersistentState("sentriface.queue.sessionId", "");
  const queueSessionIdRef = useRef(queueSessionId);
  queueSessionIdRef.current = queueSessionId;
  // Issue #124: the batch the operator is on or is opening. Unlike queueSessionIdRef it is not
  // reset by a render while another batch is still loading, so a late decision response can tell
  // that its batch is no longer the one being shown.
  const openingSessionRef = useRef(queueSessionId);
  const [qualityOnly, setQualityOnly] = usePersistentState("sentriface.queue.qualityOnly", true);
  const [queueEvent, setQueueEvent] = usePersistentState("sentriface.queue.event", null);
  const [queueEventDraft, setQueueEventDraft] = usePersistentState("sentriface.queue.eventDraft", null);
  const [regroupedDrafts, setRegroupedDrafts] = usePersistentState("sentriface.queue.regroupedDrafts", {});
  const [queueProgress, setQueueProgress] = useState(null);
  const [queueSelectedGroup, setQueueSelectedGroup] = useState(null);
  useEffect(() => {
    if (!queueSelectedGroup || queueEvent || queueEventDraft) return;
    const { date } = currentDateTimeParts();
    setQueueEventDraft({ date, time: "", endTime: "", timePrecision: "unknown", placeSeen: "", eventOccasion: "", eventContext: "unknown", eventNotes: "", eventMentionedPersonIds: [] });
  }, [queueSelectedGroup, queueEvent, queueEventDraft, setQueueEventDraft]);
  const [queueSelectedGroupId, setQueueSelectedGroupId] = usePersistentState("sentriface.queue.selectedGroupId", "");
  const selectedGroupIdRef = useRef(queueSelectedGroupId);
  selectedGroupIdRef.current = queueSelectedGroupId;
  const queueLoadGeneration = useRef(0);
  // Issue #124: the in-flight decision of each batch (Skip for now). The ref is the guard handlers
  // check before any request or render; the state, keyed by batch, only drives the busy and
  // disabled controls.
  const decisionGuard = useRef(null);
  if (!decisionGuard.current) decisionGuard.current = createDecisionGuard();
  const [queueDecisionsPending, setQueueDecisionsPending] = useState({});
  const [queueSelectedFaces, setQueueSelectedFaces] = usePersistentState("sentriface.queue.selectedFaces", []);
  const [queueAccepted, setQueueAccepted] = usePersistentState("sentriface.queue.accepted", false);
  const [queueFollowup, setQueueFollowup] = useFollowupDraft("queue", canEdit, apiPost);
  const followupRef = useRef(queueFollowup);
  followupRef.current = queueFollowup;
  const [queueFollowupDone, setQueueFollowupDone] = usePersistentState("sentriface.queue.followupDone", false);
  const [proofOnlyDuplicateCandidates, setProofOnlyDuplicateCandidates] = useState([]);
  const [queueGallery, setQueueGallery] = useState(null);
  const [queueGalleryImage, setQueueGalleryImage] = useState(null);
  const [queueReviewStats, setQueueReviewStats] = useState(emptyQueueReviewStats);
  const canceledQueueJobs = useRef(new Set());
  const queueAbortControllers = useRef(new Map());
  const restoredQueueRef = useRef(false);
  const activeEncounter = queueEncounterReviews.find((review) => review.status === "IN_PROGRESS" && review.phase !== "WAITING") || null;
  // r4 flow: confirmed grouping goes straight to Event details. Prepare the same draft the
  // face-group route would, so the Event step shows its form instead of the face queue.
  useEffect(() => {
    if (!activeEncounter || activeEncounter.phase !== "EVENT" || activeEncounter.event_details_complete || activeEncounter.target_observation_id) return;
    if (queueEventDraft?.reviewId === activeEncounter.review_id) return;
    const { date } = currentDateTimeParts();
    setQueueEvent(null);
    setQueueEventDraft(regroupedDrafts[queueSessionId]?.[activeEncounter.review_id]
      || { ...eventFromApi({ date, ...activeEncounter.event_details }), reviewId: activeEncounter.review_id });
  }, [activeEncounter?.review_id, activeEncounter?.phase, activeEncounter?.event_details_complete]);
  const activeFaceIds = activeEncounter ? new Set(activeEncounter.faces.map((face) => face.face_id)) : null;
  const visibleQueueGroups = queueAttachment && !activeEncounter ? [] : activeFaceIds ? queueGroups.map((group) => ({
    ...group, faces: group.faces.filter((face) => activeFaceIds.has(face.init_face_id)),
  })).filter((group) => group.faces.length) : queueGroups;

  const loadQueueEncounters = useCallback(async (sessionId, generation = queueLoadGeneration.current, options = {}) => {
    if (!sessionId) {
      setQueueEncounterMedia([]);
      setQueueEncounterReviews([]);
      setQueueAttachment(null);
      return;
    }
    const payload = await apiGet(`/api/queue-encounters?session_id=${encodeURIComponent(sessionId)}`, options);
    if (generation !== queueLoadGeneration.current || payload.session_id !== sessionId) return payload;
    setQueueEncounterMedia(payload.media || []);
    setQueueEncounterReviews(payload.reviews || []);
    setQueueGrouping(payload.grouping || null);
    setQueueAttachment(payload.attachment ? { ...payload.attachment, session_id: payload.session_id } : null);
    return payload;
  }, [apiGet]);

  const loadQueueGroups = useCallback(async (sessionId = queueSessionId, options = {}) => {
    openingSessionRef.current = sessionId || "";
    if (!sessionId) {
      setQueueGroups([]);
      return;
    }
    const generation = ++queueLoadGeneration.current;
    // Issue #124: while a decision waits to be read back, reads of its batch are new requests, never
    // a GET that was already in flight before the decision's request finished.
    const read = options.fresh || pendingDecision(decisionGuard.current, sessionId)?.phase === "reconciling" ? { dedupe: false } : {};
    let payload, encounters;
    try {
      payload = await apiGet(`/api/queue-groups?session_id=${encodeURIComponent(sessionId)}`, read);
      if (generation !== queueLoadGeneration.current) return payload;
      setQueueGroups(payload.groups);
      encounters = await loadQueueEncounters(sessionId, generation, read);
    } catch (failure) {
      if (generation === queueLoadGeneration.current) setQueueLoadFailure({ sessionId, message: failure.message || "This batch could not be opened." });
      throw failure;
    }
    if (generation !== queueLoadGeneration.current) return payload;
    setQueueLoadFailure(null);
    setQueueLoadedSessionId(sessionId);
    const selectedId = selectedGroupIdRef.current;
    if (typeof payload.quality_only === "boolean") setQualityOnly(payload.quality_only);
    queueSessionIdRef.current = sessionId;
    setQueueSessionId(sessionId);
    const currentGroup = reconcileQueueSelection(payload.groups, selectedId, []).group;
    setQueueReviewStats((current) => current.totalGroups ? current : {
      ...emptyQueueReviewStats, totalGroups: payload.groups.length,
      totalFaces: payload.groups.reduce((total, group) => total + group.faces.length, 0),
      skippedGroups: payload.groups.filter((group) => group.status === "skipped").length,
    });
    setQueueSelectedGroup(currentGroup);
    setQueueSelectedFaces((current) => reconcileQueueSelection(payload.groups, selectedId, current).faces);
    if ((selectedId && !currentGroup) || followupRef.current?.faceIds?.some((id) => !currentGroup?.faces.some((face) => face.init_face_id === id))) {
      resetQueueDecision();
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
    }
    // Issue #124: a decision waiting for this batch to be read back settles on the first read that
    // started after its request finished, whichever path issued it (the decision itself or Try again).
    const settled = readBackReleases(decisionGuard.current, sessionId, generation);
    if (settled) settleQueueDecision(settled, payload.groups);
    return { ...payload, encounters };
  }, [apiGet, loadQueueEncounters, queueSelectedGroupId, queueSessionId, setQueueSessionId]);

  const loadQueueSessions = useCallback(async (preferredSessionId = queueSessionId, options = {}) => {
    const generation = queueLoadGeneration.current;
    let payload;
    try {
      payload = await apiGet("/api/queue-sessions", { dedupe: false });
    } catch (failure) {
      if (generation === queueLoadGeneration.current && preferredSessionId) {
        setQueueLoadFailure({ sessionId: preferredSessionId, message: failure.message || "Review photos could not be loaded." });
      }
      throw failure;
    }
    if (generation !== queueLoadGeneration.current) return payload;
    const sessions = payload.sessions || [];
    setRegroupedDrafts(current => Object.fromEntries(Object.entries(current).filter(([id]) => sessions.some(session => session.session_id === id))));
    setRecentReviews(payload.recent_reviews || []);
    setQueueSessions(sessions);
    const selected = sessions.find((session) => session.session_id === preferredSessionId) || sessions[0] || null;
    if (!selected) {
      openingSessionRef.current = "";
      setQueueSessionId("");
      setQueueLoadedSessionId("");
      setQueueLoadFailure(null);
      setQueueGroups([]);
      setQueueEncounterMedia([]);
      setQueueEncounterReviews([]);
      setQueueAttachment(null);
      setQueueSelectedGroup(null);
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      resetQueueDecision();
      return payload;
    }
    if (selected.session_id !== queueSessionIdRef.current) {
      setQueueSelectedGroup(null);
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      resetQueueDecision();
    }
    await loadQueueGroups(selected.session_id, options);
    return payload;
  }, [apiGet, loadQueueGroups, queueSessionId, setQueueSelectedGroupId, setQueueSessionId, setRegroupedDrafts]);

  useEffect(() => {
    if (!enabled || restoredQueueRef.current) return;
    restoredQueueRef.current = true;
    loadQueueSessions().catch((error) => console.error("[sentriface-ui] unable to restore queue", error));
  }, [enabled, loadQueueSessions]);

  const scanningSessionId = queueAttachment?.recovery_state === "scanning" ? queueAttachment.session_id : "";
  useEffect(() => {
    if (!enabled || !scanningSessionId || queueProgress?.status === "running") return;
    let stopped = false;
    const refresh = async () => {
      try {
        await loadQueueSessions(scanningSessionId);
      } catch (error) {
        console.error("[sentriface-ui] unable to refresh attachment", error);
      } finally {
        if (!stopped) timer = window.setTimeout(refresh, 1200);
      }
    };
    let timer = window.setTimeout(refresh, 1200);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [enabled, loadQueueSessions, scanningSessionId, queueProgress?.status]);

  const removeClosedQueueSession = (sessionId) => {
    setQueueSessions((current) => current.filter((session) => session.session_id !== sessionId));
    if (queueSessionId === sessionId) {
      openingSessionRef.current = "";
      setQueueSessionId("");
      setQueueGroups([]);
    }
  };

  const scanQueuePath = useCallback(async (path, options = {}) => {
    const jobId = options.jobId || crypto.randomUUID();
    const startedAt = Date.now();
    let pollId = null;
    setQueueProgress((current) => ({
      ...current,
      jobId,
      status: "running",
      phase: "scanning",
      startedAt,
      totalFiles: options.totalFiles || current?.totalFiles || 0,
      uploadedFiles: options.uploadedFiles || current?.uploadedFiles || 0,
    }));
    let progressRequestInFlight = false;
    pollId = window.setInterval(async () => {
      if (progressRequestInFlight) return;
      progressRequestInFlight = true;
      try {
        const payload = await apiGet(`/api/queue-progress?job_id=${encodeURIComponent(jobId)}`, { background: true });
        if (canceledQueueJobs.current.has(jobId)) return;
        setQueueProgress((current) => normalizeQueueProgress({ ...current, ...payload, jobId, startedAt }));
      } catch {
        // Progress polling is advisory; the scan request remains authoritative.
      } finally {
        progressRequestInFlight = false;
      }
    }, 1000);
    let scannedSessionId = options.sessionId;
    let attachmentPreview;
    try {
      const payload = await apiPost("/api/queue-scan", {
        path,
        job_id: jobId,
        total_files: options.totalFiles || 0,
        uploaded_files: options.uploadedFiles || options.totalFiles || 0,
        force_bad_quality: options.includeLowQuality !== false,
        quality_only: options.qualityOnly !== false,
        target_observation_id: options.targetObservationId,
        expected_revision: options.expectedRevision,
        session_id: options.sessionId,
      }, { signal: options.signal });
      if (canceledQueueJobs.current.has(jobId)) return;
      const scanRejectedFiles = Number(payload.rejected_files || 0);
      if (scanRejectedFiles > 0) {
        notifySkippedInputs(
          scanRejectedFiles,
          Math.max(0, Number(options.uploadedFiles || options.totalFiles || 0) - scanRejectedFiles),
        );
      }
      scannedSessionId = payload.session_id;
      setQueueCompletion(null);
      if (options.fileHints) {
        const byPath = new Map();
        for (const hint of options.fileHints) {
          const hints = byPath.get(hint.path) || [];
          hints.push(hint);
          byPath.set(hint.path, hints);
        }
        setHintsBySession(current => ({ ...current, [payload.session_id]: byPath }));
      }
      queueSessionIdRef.current = payload.session_id;
      openingSessionRef.current = payload.session_id;
      ++queueLoadGeneration.current;
      setQueueSessionId(payload.session_id);
      setQueueGroups(payload.groups);
      setQueueEncounterMedia(payload.media || []);
      setQueueEncounterReviews([]);
      // The scan response carries the new batch's groups and photos, so it is fully loaded.
      setQueueLoadFailure(null);
      setQueueLoadedSessionId(payload.session_id);
      setQueueAttachment(options.targetObservationId ? {
        session_id: payload.session_id,
        observation_id: options.targetObservationId, recovery_state: "scanning",
        expected_revision: options.expectedRevision,
      } : null);
      setQueueSessions((current) => [
        queueSessionSummary(payload.session_id, payload.groups, path),
        ...current.filter((session) => session.session_id !== payload.session_id),
      ]);
      setQueueReviewStats({
        ...emptyQueueReviewStats,
        totalGroups: payload.groups.length,
        totalFaces: payload.groups.reduce((total, group) => total + (group.faces?.length || 0), 0),
      });
      resetQueueReview();
      if (options.targetObservationId) {
        const usable = (payload.media || []).filter((item) => !item.finalized_encounter && !item.excluded);
        const conflicts = (payload.media || []).filter((item) => item.finalized_encounter);
        if (conflicts.length) showToast(conflicts.every((item) => item.finalized_encounter.observation_id === options.targetObservationId)
          ? "Selected exact media is already attached to this Event." : "Some exact media already belongs to another finalized Event; it was excluded.", "yellow");
        if (usable.length) {
          const planned = await apiPost("/api/encounter-attach-media", {
            observation_id: options.targetObservationId, expected_revision: options.expectedRevision,
            session_id: payload.session_id, media_ids: usable.map((item) => item.media_id),
          });
          setQueueEncounterReviews(planned.reviews);
        } else if (!options.previewAttachment) {
          throw new Error("No new media to attach. Exact media already belongs to a finalized Event.");
        }
        const refreshed = await loadQueueGroups(payload.session_id);
        if (options.previewAttachment) {
          const queue = refreshed.encounters || await apiGet(`/api/queue-encounters?session_id=${encodeURIComponent(payload.session_id)}`, { dedupe: false });
          const filenames = new Map((options.fileHints || []).map(hint => [hint.path, hint.name]));
          attachmentPreview = {
            ...queue.attachment, session_id: payload.session_id,
            media: queue.media.map(item => ({ ...item, name: filenames.get(item.media_path) })),
          };
        }
      }
      setQueueProgress((current) => normalizeQueueProgress({
        ...current,
        jobId,
        status: "done",
        phase: "done",
        session_id: payload.session_id,
        groups: payload.groups.length,
        finishedAt: Date.now(),
      }));
      return attachmentPreview;
    } catch (error) {
      if (options.signal?.aborted || canceledQueueJobs.current.has(jobId)) return;
      if (options.targetObservationId) {
        try { await loadQueueSessions(scannedSessionId || ""); }
        catch { /* Durable ownership will reconcile when the server is reachable. */ }
      }
      setQueueProgress((current) => normalizeQueueProgress({
        ...current,
        jobId,
        status: "failed",
        phase: "failed",
        finishedAt: Date.now(),
      }));
      throw error;
    } finally {
      if (pollId) window.clearInterval(pollId);
      canceledQueueJobs.current.delete(jobId);
      window.setTimeout(() => {
        setQueueProgress((current) => current?.jobId === jobId && current.status === "done" ? null : current);
      }, 900);
    }
  }, [apiGet, apiPost, notifySkippedInputs, setQueueSessionId, showToast, loadQueueGroups, loadQueueSessions]);

  const scanQueueFiles = async (files, options = {}) => {
    const jobId = options.jobId || crypto.randomUUID();
    const prepared = await prepareImageFiles(files, options.source || "queue");
    if (canceledQueueJobs.current.delete(jobId)) return;
    const imageFiles = prepared.validFiles;
    if (!imageFiles.length) {
      setQueueProgress(null);
      if (prepared.rejected.length) {
        notifySkippedInputs(prepared.rejected.length, 0);
      } else {
        showToast("Choose or drop images", "yellow");
      }
      return;
    }
    const startedAt = options.startedAt || Date.now();
    const abortController = new AbortController();
    queueAbortControllers.current.set(jobId, abortController);
    setQueueProgress({
      jobId,
      status: "running",
      phase: "uploading",
      totalFiles: imageFiles.length,
      uploadedFiles: 0,
      totalImages: 0,
      imagesScanned: 0,
      facesDetected: 0,
      embeddingsGenerated: 0,
      groups: 0,
      startedAt,
    });
    const onProgress = (progress) => {
      setQueueProgress((current) => normalizeQueueProgress({ ...current, ...progress, jobId, startedAt }));
    };
    try {
      const upload = imageFiles.length === 1
        ? await uploadFile(imageFiles[0], { onProgress, signal: abortController.signal })
        : await uploadFolder(imageFiles, { onProgress, signal: abortController.signal });
      const rejectedCount = prepared.rejected.length + upload.rejectedFiles;
      notifySkippedInputs(rejectedCount, upload.uploadedFiles);
      if (!upload.path) {
        setQueueProgress(null);
        return;
      }
      if (abortController.signal.aborted) return;
      return await scanQueuePath(upload.path, {
        jobId,
        fileHints: upload.fileHints,
        previewAttachment: options.previewAttachment,
        totalFiles: upload.uploadedFiles,
        uploadedFiles: upload.uploadedFiles,
        signal: abortController.signal,
        qualityOnly,
        targetObservationId: options.targetObservationId,
        expectedRevision: options.expectedRevision,
      });
    } catch (error) {
      if (abortController.signal.aborted || error?.name === "AbortError") return;
      setQueueProgress((current) => normalizeQueueProgress({
        ...current,
        jobId,
        status: "failed",
        phase: "failed",
        error: readableUploadError(error),
        finishedAt: Date.now(),
      }));
      throw error;
    } finally {
      queueAbortControllers.current.delete(jobId);
      canceledQueueJobs.current.delete(jobId);
    }
  };

  const queueDrop = async (event) => {
    event.preventDefault();
    const jobId = crypto.randomUUID();
    const startedAt = Date.now();
    setQueueProgress({
      jobId,
      status: "running",
      phase: "uploading",
      totalFiles: 0,
      uploadedFiles: 0,
      totalImages: 0,
      imagesScanned: 0,
      facesDetected: 0,
      embeddingsGenerated: 0,
      groups: 0,
      startedAt,
    });
    const files = await droppedImageFiles(event.dataTransfer);
    if (canceledQueueJobs.current.delete(jobId)) return;
    if (!files.length) {
      setQueueProgress(null);
      showToast("Drop image files or a folder", "yellow");
      return;
    }
    await scanQueueFiles(files, { jobId, startedAt, source: "queue-drop" });
  };

  const cancelQueueProcessing = async () => {
    if (queueProgress?.status === "failed") {
      setQueueProgress(null);
      return;
    }
    const jobId = queueProgress?.jobId;
    if (!jobId) return;
    const previousPhase = queueProgress.phase;
    const abortController = queueAbortControllers.current.get(jobId);
    canceledQueueJobs.current.add(jobId);

    if (previousPhase === "uploading") {
      abortController?.abort();
      setQueueProgress(null);
      showToast("Queue upload canceled", "yellow");
      return;
    }

    setQueueProgress((current) => current?.jobId === jobId
      ? { ...current, status: "cancelling", phase: "cancelling" }
      : current);
    try {
      const cancellation = await apiPost("/api/queue-cancel", { job_id: jobId }, { silent: true });
      if (!cancellation.cancel_requested && cancellation.status === "done") {
        canceledQueueJobs.current.delete(jobId);
        abortController?.abort();
        setQueueProgress(null);
        await loadQueueSessions();
        showToast("Queue processing had already finished", "yellow");
        return;
      }
      // Abort the original HTTP request only after the independent cancellation
      // request reached the server. Then wait for backend rollback/cleanup.
      abortController?.abort();
      const deadline = Date.now() + 30_000;
      let terminal = null;
      while (Date.now() < deadline) {
        const snapshot = await apiGet(
          `/api/queue-progress?job_id=${encodeURIComponent(jobId)}`,
          { silent: true, timeoutMs: 5_000 },
        );
        setQueueProgress((current) => current?.jobId === jobId
          ? normalizeQueueProgress({ ...current, ...snapshot, jobId })
          : current);
        if (["cancelled", "done", "failed"].includes(snapshot.status)) {
          terminal = snapshot;
          break;
        }
        await new Promise((resolve) => window.setTimeout(resolve, 750));
      }
      if (terminal?.status === "cancelled") {
        setQueueProgress(null);
        showToast("Queue processing canceled and temporary files cleaned up", "yellow");
      } else if (terminal?.status === "done") {
        canceledQueueJobs.current.delete(jobId);
        setQueueProgress(null);
        await loadQueueSessions();
        showToast("Queue processing had already finished", "yellow");
      } else if (terminal?.status === "failed") {
        throw new Error(terminal.error || "Queue cleanup failed after cancellation");
      } else {
        showToast(
          "Cancellation was accepted. Backend cleanup is still finishing; keep SentriFace open.",
          "yellow",
          { title: "Cleanup still in progress", autoClose: 8000 },
        );
      }    } catch (error) {
      canceledQueueJobs.current.delete(jobId);
      setQueueProgress((current) => current?.jobId === jobId
        ? { ...current, status: "running", phase: previousPhase }
        : current);
      showToast(
        error?.message || "The server could not cancel queue processing",
        "red",
        { title: "Cancellation failed" },
      );
    }
  };

  const openQueueGroup = (group, faceId) => {
    setQueueCompletion(null);
    if (activeEncounter && !activeEncounter.event_details_complete) {
      const { date } = currentDateTimeParts();
      setQueueEvent(null);
      setQueueEventDraft(current => current?.reviewId === activeEncounter.review_id ? current :
        regroupedDrafts[queueSessionId]?.[activeEncounter.review_id] || { ...eventFromApi({ date, ...activeEncounter.event_details }), reviewId: activeEncounter.review_id });
    } else if (activeEncounter?.event_details_complete) {
      setQueueEvent({ ...eventFromApi(activeEncounter.event_details), reviewId: activeEncounter.review_id });
      setQueueEventDraft(null);
    }
    setQueueSelectedGroup(group);
    selectedGroupIdRef.current = group.group_id;
    setQueueSelectedGroupId(group.group_id);
    resetQueueDecision();
    const ids = group.faces.map(face => face.init_face_id);
    setQueueSelectedFaces(activeEncounter ? [ids.includes(faceId) ? faceId : ids[0]].filter(Boolean) : ids);
  };

  const selectQueueSession = async (sessionId) => {
    if (!sessionId || sessionId === queueSessionId) return;
    setQueueCompletion(null);
    queueSessionIdRef.current = sessionId;
    openingSessionRef.current = sessionId;
    ++queueLoadGeneration.current;
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    resetQueueDecision();
    setQueueReviewStats(emptyQueueReviewStats);
    await loadQueueGroups(sessionId);
  };

  const discardQueueSession = async (discardedSessionId = queueSessionId, { dismissAttachment = false } = {}) => {
    if (!discardedSessionId) return;
    const path = `/api/queue-session?session_id=${encodeURIComponent(discardedSessionId)}`;
    await apiDelete(dismissAttachment ? `${path}&dismiss_attachment=true` : path);
    if (queueSessionIdRef.current !== discardedSessionId) {
      await loadQueueSessions(queueSessionIdRef.current);
      return;
    }
    ++queueLoadGeneration.current;
    queueSessionIdRef.current = "";
    openingSessionRef.current = "";
    setQueueProgress(null);
    setQueueSessionId("");
    setQueueGroups([]);
    setQueueEncounterMedia([]);
    setQueueEncounterReviews([]);
    setQueueAttachment(null);
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    resetQueueDecision();
    setQueueReviewStats(emptyQueueReviewStats);
    setQueueSessions((current) => current.filter((session) => session.session_id !== discardedSessionId));
    showToast(dismissAttachment ? "Attach Media draft dismissed" : "Queue session and its pending photos were discarded", "yellow");
    await loadQueueSessions("");
  };

  const toggleQueueFace = (faceId) => {
    if (queueAccepted || queueDecisionBlocked()) return;
    setQueueSelectedFaces((current) => (
      current.includes(faceId) ? current.filter((item) => item !== faceId) : [...current, faceId]
    ));
  };

  const selectAllQueueFaces = () => {
    if (queueAccepted || queueDecisionBlocked()) return;
    setQueueSelectedFaces((queueSelectedGroup?.faces || []).map((face) => face.init_face_id));
  };

  const clearQueueFaces = () => {
    if (queueAccepted || queueDecisionBlocked()) return;
    setQueueSelectedFaces([]);
  };

  const queueAcceptExisting = async (selectedPerson = null) => {
    if (queueDecisionBlocked()) return;
    const best = selectedPerson || queueSelectedGroup?.matches?.[0];
    if (!queueSelectedGroup || !best || isNewPersonSuggestion(best)) return;
    const faceIds = selectedOrGroupFaceIds();
    setQueueAccepted(true);
    openQueueFollowup({
      name: best.name, personId: best.draft_created ? "" : best.person_id,
      decision: best.draft_created ? "new" : "existing", action: best.draft_created ? "draft" : "existing",
      draftPersonKey: best.draft_person_key, draftMetadata: best.metadata, faceIds,
    });
  };

  const queueNewPerson = async () => {
    if (!queueSelectedGroup || queueDecisionBlocked()) return;
    const faceIds = selectedOrGroupFaceIds();
    setQueueAccepted(true);
    openQueueFollowup({ name: "", personId: "", decision: "new", action: "new", faceIds });
  };

  const queueSelectExisting = () => {
    // A picker selection changes the proposed identity, but does not commit it.
    // Discard any new-person draft and require a fresh explicit Accept action.
    setQueueAccepted(false);
    setQueueFollowup(null);
    setQueueFollowupDone(false);
    setProofOnlyDuplicateCandidates([]);
  };

  const queueDiscard = async () => {
    if (!queueSelectedGroup || queueDecisionBlocked()) return;
    const faceIds = selectedQueueFaceIds();
    if (activeEncounter) {
      const payload = await apiPost("/api/queue-encounter-decision", {
        review_id: activeEncounter.review_id, face_ids: faceIds, decision: "EXCLUDE",
      });
      setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      await loadQueueGroups(queueSelectedGroup.session_id);
      setQueueSelectedGroup(null);
      resetQueueDecision();
      showToast("Faces excluded from Event draft", "yellow");
      return;
    }
    const payload = await apiPost("/api/queue-discard", {
      session_id: queueSelectedGroup.session_id,
      group_id: queueSelectedGroup.group_id,
      face_ids: faceIds,
    });
    showToast(`Discarded ${faceIds.length} face(s)`);
    resetQueueDecision();
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    if (payload.session_closed) {
      setQueueProgress(null);
      removeClosedQueueSession(queueSelectedGroup.session_id);
    }
    setQueueGroups(payload.groups || []);
    if (!payload.session_closed) setQueueSessions((current) => current.map((session) => session.session_id === queueSelectedGroup.session_id
        ? queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at)
        : session));
  };

  const discardQueueGroup = async (group) => {
    if (!group?.faces?.length || queueDecisionBlocked()) return;
    if (activeEncounter) {
      const payload = await apiPost("/api/queue-encounter-decision", {
        review_id: activeEncounter.review_id,
        face_ids: group.faces.map((face) => face.init_face_id), decision: "EXCLUDE",
      });
      setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      await loadQueueGroups(group.session_id);
      setQueueSelectedGroup(null);
      resetQueueDecision();
      return;
    }
    const payload = await apiPost("/api/queue-discard", {
      session_id: group.session_id,
      group_id: group.group_id,
      face_ids: group.faces.map((face) => face.init_face_id),
    });
    if (queueSelectedGroup?.group_id === group.group_id) {
      setQueueSelectedGroup(null);
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      resetQueueDecision();
    }
    if (payload.session_closed) {
      setQueueProgress(null);
      removeClosedQueueSession(group.session_id);
    }
    setQueueGroups(payload.groups || []);
    if (!payload.session_closed) setQueueSessions((current) => current.map((session) => session.session_id === group.session_id
        ? queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at)
        : session));
    showToast(`Discarded group with ${group.faces.length} face(s)`, "yellow");
  };

  const updateQueueFollowup = (field, value) => {
    if (followupRef.current) followupRef.current = { ...followupRef.current, [field]: value };
    setQueueFollowup((current) => current ? { ...current, [field]: value } : current);
  };

  const updateQueueEvent = (field, value) => setQueueEventDraft((current) => current ? { ...current, edited: true, [field]: value } : current);
  const confirmQueueEvent = async (event, values = queueEventDraft, snapshot) => {
    event.preventDefault();
    if (!values || !activeEncounter) return;
    const details = eventToApi(values);
    const payload = await apiPost("/api/queue-encounter-event", {
      review_id: snapshot?.review_id || activeEncounter.review_id, expected_review_revision: snapshot?.revision || activeEncounter.revision,
      session_id: snapshot?.session_id || activeEncounter.session_id, event_details: details,
    });
    if (queueSessionIdRef.current !== payload.review.session_id) return;
    setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
    setQueueEvent({
      ...eventFromApi(payload.review.event_details), reviewId: payload.review.review_id,
    });
    setQueueEventDraft(null);
  };

  const clearQueueFollowupForm = () => {
    const { date, time } = currentDateTimeParts();
    setQueueFollowup((current) => current ? {
      ...current,
      date: queueEvent?.date || date,
      time: queueEvent?.time ?? time,
      timePrecision: queueEvent?.timePrecision || "exact",
      endTime: queueEvent?.endTime || "",
      eventContext: queueEvent?.eventContext || "unknown",
      eventNotes: queueEvent?.eventNotes || "",
      eventMentionedPersonIds: queueEvent?.eventMentionedPersonIds || [],
      rank: "",
      placeSeen: queueEvent?.placeSeen || "",
      eventOccasion: queueEvent?.eventOccasion || "",
      country: "",
      importance: current.action === "new" ? NEW_PERSON_IMPORTANCE_OPTIONS[1] : "",
      addedBy: "",
      notes: "",
      mentionedPersonIds: [],
      poorFaceChoices: Object.fromEntries((current.poorFaces || []).map((face) => [face.id, "PROOF_ONLY"])),
      name: current.action === "new" ? "" : current.name,
    } : current);
    setQueueFollowupDone(false);
  };

  // Issue #122 B1: `overrides` carries a just-confirmed temporary name before state settles.
  const confirmQueueFollowup = async (event, createAnyway = false, overrides = null) => {
    event.preventDefault();
    if (queueDecisionBlocked()) return;
    const queueFollowup = followupRef.current && { ...followupRef.current, ...(overrides || {}) };
    if (!queueFollowup?.faceIds?.length || !queueSelectedGroup) return;
    for (const field of ["name", "rank", "country", "importance"]) queueFollowup[field] = String(queueFollowup[field] || "").trim();
    const required = queueFollowup.action === "new" ? [["name", "Name"], ["importance", "Tag"],
      ...(rankCountry ? [["rank", "Rank"], ["country", "Country"]] : [])] : [];
    const missing = required.filter(([field]) => !String(queueFollowup[field] || "").trim()).map(([, label]) => label);
    if (missing.length) { showToast(`Required: ${missing.join(", ")}`, "red"); return; }
    if (queueFollowup.action === "new" && !createAnyway) {
      const duplicateCheck = await apiPost("/api/proof-only-duplicate-check", {
        session_id: queueSelectedGroup.session_id,
        group_id: queueSelectedGroup.group_id,
        face_ids: queueFollowup.faceIds,
        review_id: activeEncounter?.review_id,
      });
      if (duplicateCheck.candidates?.length) {
        setProofOnlyDuplicateCandidates(duplicateCheck.candidates);
        return;
      }
    }
    const confirmedSessionId = queueSelectedGroup.session_id;
    if (activeEncounter) {
      const detail = {
        ...(rankCountry ? { rank: queueFollowup.rank, country: queueFollowup.country } : {}),
        importance: queueFollowup.importance, added_by: queueFollowup.addedBy,
        proof_only_duplicate_override: createAnyway,
      };
      const payload = await apiPost("/api/queue-encounter-decision", {
        review_id: activeEncounter.review_id,
        face_ids: queueFollowup.faceIds,
        decision: ["new", "draft"].includes(queueFollowup.action) ? "ACCEPT_NEW_PERSON" : "ACCEPT_EXISTING_PERSON",
        person_id: queueFollowup.personId || undefined,
        new_person_key: ["new", "draft"].includes(queueFollowup.action) ? (queueFollowup.draftPersonKey || queueFollowup.identityOperationId) : undefined,
        new_person_name: ["new", "draft"].includes(queueFollowup.action) ? queueFollowup.name : undefined,
        new_person_metadata: ["new", "draft"].includes(queueFollowup.action) ? {
          ...(rankCountry ? { rank: queueFollowup.rank, country: queueFollowup.country } : {}),
          importance: queueFollowup.importance, added_by: queueFollowup.addedBy,
        } : undefined,
        notes: queueFollowup.notes,
        mentioned_person_ids: queueFollowup.mentionedPersonIds || [],
        quality_choices: queueFollowup.poorFaceChoices || {},
        recognition_detail: detail,
      });
      setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      await loadQueueGroups(confirmedSessionId);
      setQueueFollowup(null);
      setQueueFollowupDone(false);
      setProofOnlyDuplicateCandidates([]);
      setQueueSelectedFaces([]);
      setQueueAccepted(false);
      setQueueSelectedGroup(null);
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      return;
    }
    const payload = queueFollowup.action === "new"
      ? await apiPost("/api/queue-confirm-new", {
        session_id: queueSelectedGroup.session_id,
        group_id: queueSelectedGroup.group_id,
        face_ids: queueFollowup.faceIds,
        name: queueFollowup.name,
        notes: queueFollowup.notes,
        mentioned_person_ids: queueFollowup.mentionedPersonIds || [],
        operation_id: queueFollowup.identityOperationId,
        decision: queueFollowup.decision,
        date: queueFollowup.date,
        time: queueFollowup.time,
        time_precision: queueFollowup.timePrecision,
        end_time: queueFollowup.endTime,
        event_context: queueFollowup.eventContext,
        event_notes: queueFollowup.eventNotes,
        event_mentioned_person_ids: queueFollowup.eventMentionedPersonIds || [],
        ...(rankCountry ? { rank: queueFollowup.rank, country: queueFollowup.country } : {}),
        importance: queueFollowup.importance,
        place_seen: queueFollowup.placeSeen,
        event_occasion: queueFollowup.eventOccasion,
        added_by: queueFollowup.addedBy,
        quality_choices: queueFollowup.poorFaceChoices || {},
        proof_only_duplicate_override: createAnyway,
      })
      : await apiPost("/api/queue-confirm-existing", {
        session_id: queueSelectedGroup.session_id,
        group_id: queueSelectedGroup.group_id,
        face_ids: queueFollowup.faceIds,
        person_id: queueFollowup.personId,
        operation_id: queueFollowup.identityOperationId,
        notes: queueFollowup.notes,
        mentioned_person_ids: queueFollowup.mentionedPersonIds || [],
        name: queueFollowup.name,
        decision: queueFollowup.decision,
        date: queueFollowup.date,
        time: queueFollowup.time,
        time_precision: queueFollowup.timePrecision,
        end_time: queueFollowup.endTime,
        event_context: queueFollowup.eventContext,
        event_notes: queueFollowup.eventNotes,
        event_mentioned_person_ids: queueFollowup.eventMentionedPersonIds || [],
        ...(rankCountry ? { rank: queueFollowup.rank, country: queueFollowup.country } : {}),
        importance: queueFollowup.importance,
        place_seen: queueFollowup.placeSeen,
        event_occasion: queueFollowup.eventOccasion,
        added_by: queueFollowup.addedBy,
        quality_choices: queueFollowup.poorFaceChoices || {},
      });
    await onGraphMutation?.(payload);
    const entries = payload.accepted || [];
    if (payload.session_closed) removeClosedQueueSession(confirmedSessionId);
    else {
      setQueueGroups(payload.groups || []);
      setQueueSessions((current) => current.map((session) => session.session_id === confirmedSessionId
        ? queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at)
        : session));
    }
    setQueueFollowupDone(true);
    setProofOnlyDuplicateCandidates([]);
    setQueueSelectedFaces([]);
    setQueueAccepted(false);
    setQueueGallery(null);
    setQueueGalleryImage(null);
    setQueueReviewStats((current) => ({
      ...current,
      reviewedGroups: current.reviewedGroups + 1,
      processedFaces: current.processedFaces + entries.length,
      personsUpdated: current.personsUpdated + (entries.length ? 1 : 0),
      activities: [
        ...current.activities,
        {
          label: queueFollowup.name || "New person",
          detail: `${entries.length} photo${entries.length === 1 ? "" : "s"} confirmed`,
        },
      ],
    }));
    await loadPeople({ dedupe: false });
    showToast(`Queue details confirmed for ${entries.length} face(s)`);
    window.setTimeout(() => {
      setQueueFollowup(null);
      setQueueFollowupDone(false);
      setQueueSelectedGroup(null);
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      setQueueEvent(null);
      setQueueEventDraft(null);
    }, 1000);
  };

  const useProofOnlyDuplicatePerson = (candidate) => {
    setProofOnlyDuplicateCandidates([]);
    setQueueFollowup((current) => current ? {
      ...current, action: candidate.draft_created ? "draft" : "existing", decision: candidate.draft_created ? "new" : "existing",
      personId: candidate.draft_created ? "" : candidate.person_id, name: candidate.name,
      draftPersonKey: candidate.draft_person_key,
      rank: candidate.metadata?.rank || "", country: candidate.metadata?.country || "",
      importance: candidate.metadata?.importance || current.importance, addedBy: candidate.metadata?.added_by || current.addedBy,
    } : current);
  };

  const createAfterProofOnlyDuplicateCheck = () => {
    setProofOnlyDuplicateCandidates([]);
    return confirmQueueFollowup({ preventDefault() {} }, true);
  };

  // Issue #124: the guard is taken before the request, so another Skip, New person or any other
  // decision for this batch is refused until the skip and the read of the batch have settled.
  const queueSkipGroup = async () => {
    const group = queueSelectedGroup;
    // Skip is offered only while no face form is open; it never discards an open decision draft.
    if (!group || followupRef.current) return;
    const operation = beginQueueDecision("skip", group);
    if (!operation) return;
    const encounter = activeEncounter;
    let payload;
    try {
      payload = await apiPost("/api/queue-skip", { session_id: group.session_id, group_id: group.group_id });
    } catch (error) {
      if (definitelyRejected(error)) {
        // Refused before anything was written: the face and its selection stay as they were, the
        // error is shown, and Skip can be chosen again.
        endQueueDecision(operation);
        throw error;
      }
      // No answer, or one that does not say whether the skip was saved. Read the batch back before
      // anything else can decide this face; the request is never repeated on the operator's behalf.
      await readBackQueueDecision(operation, "uncertain");
      return;
    }
    // A response for a batch that is no longer open changes nothing on screen.
    if (!queueDecisionCurrent(operation)) {
      endQueueDecision(operation);
      return;
    }
    if (encounter) {
      setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      showToast(payload.resumed ? "Skipped groups are back for review" : "Group skipped for now. It comes back after the other groups.", "yellow");
      await readBackQueueDecision(operation, "committed");
      return;
    }
    setQueueGroups(payload.groups);
    setQueueSessions((current) => current.map((session) => session.session_id === group.session_id
      ? queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at)
      : session));
    setQueueReviewStats((current) => ({
      ...current,
      skippedGroups: current.skippedGroups + 1,
      activities: [...current.activities, {
        label: group.group_id,
        detail: `${group.faces.length} photo${group.faces.length === 1 ? "" : "s"} skipped`,
      }],
    }));
    showToast("Group skipped for now", "yellow");
    // Batches saved before Event review: the response carries the batch's groups, so it is the read.
    operation.outcome = "committed";
    if (releaseDecision(decisionGuard.current, operation)) settleQueueDecision(operation, payload.groups);
  };

  const queueResumeSkipped = async () => {
    if (!queueSessionId || queueDecisionBlocked()) return;
    const payload = await apiPost("/api/queue-resume-skipped", { session_id: queueSessionId });
    // The resume response lists every session group; with an active Encounter only its undecided faces belong in the queue.
    if (activeEncounter) {
      selectedGroupIdRef.current = "";
      setQueueSelectedGroupId("");
      await loadQueueGroups(queueSessionId);
    } else {
      setQueueGroups(payload.groups);
      setQueueSessions((current) => current.map((session) => session.session_id === queueSessionId
        ? { ...session, ...queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at) }
        : session));
    }
    setQueueReviewStats((current) => ({ ...current, skippedGroups: 0 }));
    showToast(`${payload.resumed} skipped group${payload.resumed === 1 ? " is" : "s are"} back for review`);
  };

  const queueRejectSuggestedMatch = async () => {
    const best = queueSelectedGroup?.matches?.[0];
    if (!queueSelectedGroup || !best || best.draft_created || queueDecisionBlocked()) return;
    const payload = await apiPost("/api/queue-reject-match", {
      session_id: queueSelectedGroup.session_id,
      group_id: queueSelectedGroup.group_id,
      person_id: best.person_id,
    });
    setQueueGroups(payload.groups);
    setQueueSessions((current) => current.map((session) => session.session_id === queueSessionId
      ? queueSessionSummary(session.session_id, payload.groups, session.source_path, session.created_at)
      : session));
    setQueueSelectedGroup(null);
    resetQueueDecision();
    showToast(`Removed ${best.name} as the suggestion`, "yellow");
  };

  const loadQueuePeopleCandidates = async (sessionId, groupId) => apiGet(
    `/api/queue-person-candidates?session_id=${encodeURIComponent(sessionId)}&group_id=${encodeURIComponent(groupId)}`,
  );

  const openQueueGallery = async (personId, { inspectOnly = false } = {}) => {
    if (!personId) return;
    const payload = await apiGet(`/api/person?person_id=${encodeURIComponent(personId)}&view=effective`, { dedupe: false });
    requirePersonContract(payload.person);
    if (!inspectOnly) setQueueGallery(payload);
    return payload;
  };

  const queueGalleryBack = () => {
    setQueueGallery(null);
  };

  const selectQueueGalleryImage = (path) => {
    const embedding = queueGallery?.embeddings?.find((record) => (
      record.source_image === path || record.crop_path === path
    ));
    setQueueGalleryImage(embedding?.source_image || path);
  };

  function selectedQueueFaceIds() {
    if (!queueSelectedFaces.length) {
      showToast("Select faces first", "yellow");
      throw new Error("No queue faces selected");
    }
    return queueSelectedFaces;
  }

  function selectedOrGroupFaceIds() {
    return selectedQueueFaceIds();
  }

  function openQueueFollowup({ name, personId, decision, action, faceIds, draftPersonKey, draftMetadata }) {
    const { date, time } = currentDateTimeParts();
    const poorFaces = (queueSelectedGroup?.faces || [])
      .filter((face) => faceIds.includes(face.init_face_id) && face.quality?.status === "bad")
      .map((face) => ({ id: face.init_face_id, image: face.source_image || face.crop_path }));
    setQueueFollowup({
      date: queueEvent?.date || date,
      time: queueEvent?.time ?? time,
      timePrecision: queueEvent?.timePrecision || "exact",
      endTime: queueEvent?.endTime || "",
      eventContext: queueEvent?.eventContext || "unknown",
      eventNotes: queueEvent?.eventNotes || "",
      eventMentionedPersonIds: queueEvent?.eventMentionedPersonIds || [],
      rank: draftMetadata?.rank || "",
      placeSeen: queueEvent?.placeSeen || "",
      eventOccasion: queueEvent?.eventOccasion || "",
      country: draftMetadata?.country || "",
      importance: draftMetadata?.importance || (action === "new" ? NEW_PERSON_IMPORTANCE_OPTIONS[1] : ""),
      addedBy: draftMetadata?.added_by || "",
      notes: "",
      mentionedPersonIds: [],
      name,
      personId,
      decision,
      action,
      draftPersonKey,
      faceIds,
      poorFaces,
      poorFaceChoices: Object.fromEntries(poorFaces.map((face) => [face.id, "PROOF_ONLY"])),
      identityOperationId: crypto.randomUUID(),
    });
    setQueueFollowupDone(false);
  }

  function resetQueueDecision() {
    setQueueSelectedFaces([]);
    setQueueAccepted(false);
    setQueueFollowup(null);
    setQueueFollowupDone(false);
    setQueueGallery(null);
    setQueueGalleryImage(null);
  }

  function resetQueueReview() {
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    resetQueueDecision();
  }

  function closeQueueReview() {
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    resetQueueDecision();
  }

  // Issue #124: the decision guard for the open batch (see queueDecisionGuard.js).
  function beginQueueDecision(kind, group) {
    const operation = acquireDecision(decisionGuard.current, {
      kind, sessionId: group.session_id, groupId: group.group_id, reviewId: activeEncounter?.review_id || null,
    });
    if (operation) {
      setQueueDecisionsPending((current) => ({ ...current,
        [operation.sessionId]: { id: operation.id, kind, sessionId: operation.sessionId, groupId: operation.groupId } }));
    }
    return operation;
  }

  function queueDecisionBlocked() {
    return decisionBlocked(decisionGuard.current, openingSessionRef.current);
  }

  // The operation still holds its batch's guard, and that batch is still the one on screen (not
  // merely the last one rendered while another batch loads).
  function queueDecisionCurrent(operation) {
    return ownsDecision(decisionGuard.current, operation) && openingSessionRef.current === operation.sessionId;
  }

  function clearPendingDecision(operation) {
    setQueueDecisionsPending((current) => {
      if (current[operation.sessionId]?.id !== operation.id) return current;
      const others = { ...current };
      delete others[operation.sessionId];
      return others;
    });
  }

  function endQueueDecision(operation) {
    if (releaseDecision(decisionGuard.current, operation)) clearPendingDecision(operation);
  }

  // Leaves the face only while it is still the one the decision was about, in the same batch.
  function leaveDecidedFace(operation) {
    if (openingSessionRef.current !== operation.sessionId || selectedGroupIdRef.current !== operation.groupId) return;
    setQueueSelectedGroup(null);
    selectedGroupIdRef.current = "";
    setQueueSelectedGroupId("");
    resetQueueDecision();
  }

  // Reads the batch back through the existing load. If that read fails, the existing recovery
  // state (This batch could not be opened · Try again) takes over and the decision stays locked
  // until a later read of the batch succeeds (see loadQueueGroups).
  async function readBackQueueDecision(operation, outcome) {
    if (!queueDecisionCurrent(operation)) {
      endQueueDecision(operation);
      return;
    }
    awaitReadBack(decisionGuard.current, operation, outcome, queueLoadGeneration.current);
    try {
      await loadQueueGroups(operation.sessionId, { fresh: true });
      // A newer read of the batch replaced this one and settles the decision when it arrives. A
      // confirmed skip still leaves its face now, so the face is never shown as undecided.
      if (outcome === "committed" && ownsDecision(decisionGuard.current, operation)) leaveDecidedFace(operation);
    } catch {
      if (!ownsDecision(decisionGuard.current, operation)) return;
      leaveDecidedFace(operation);
      if (outcome === "uncertain") {
        showToast("Choose Try again to read this batch before deciding this face.", "orange", { title: "Skip for now was not confirmed" });
      }
    }
  }

  // Applies the outcome once the batch has been read back (or, for older batches, returned by the
  // request itself), then lets the next decision start.
  function settleQueueDecision(operation, groups = []) {
    const stillPending = groups.some((group) => group.group_id === operation.groupId && group.status === "pending");
    if (operation.outcome === "committed" || !stillPending) leaveDecidedFace(operation);
    if (operation.outcome === "uncertain") {
      if (stillPending) showToast("SentriFace read this batch again. This face still needs a decision.", "orange", { title: "Skip for now was not confirmed" });
      else showToast("Group skipped for now. It comes back after the other groups.", "yellow");
    }
    clearPendingDecision(operation);
  }

  const reviewFaces = queueEncounterReviews.filter(review => review.status !== "CANCELLED").flatMap(review => review.faces);
  const eligibleMedia = queueEncounterMedia.filter(item => !item.excluded && !item.finalized_encounter);
  return {
    state: {
      queueSessions: queueSessions.map(session => ({
        ...session,
        unresolved_face_count: queueCounts ? queueCounts.by_session?.[session.session_id] ?? 0 : session.unresolved_face_count,
        ...(session.session_id === queueSessionId ? {
          cover_photos: queueEncounterMedia.slice(0, 3).map(item => item.media_path),
          photo_count: queueEncounterMedia.length,
          total_faces: queueEncounterReviews.length ? reviewFaces.length : eligibleMedia.reduce((total, item) => total + item.face_count, 0),
          decided_faces: reviewFaces.filter(face => face.decision && face.decision !== "SKIP").length,
          skipped_faces: reviewFaces.filter(face => face.skipped).length,
          event_count: queueEncounterReviews.length,
          finished_events: queueEncounterReviews.filter(review => review.status === "COMPLETED").length,
        } : {}),
      })),
      recentReviews,
      unresolvedFaceCount: queueCounts?.unresolved_face_count,
      queueGroups,
      queueCompletion,
      queueEncounterMedia: queueEncounterMedia.map(item => ({
        ...item, fileHints: hintsBySession[queueSessionId]?.get(item.media_path) || [],
      })),
      queueEncounterReviews,
      queueGrouping,
      queueAttachment,
      queueActiveEncounter: activeEncounter,
      queueVisibleGroups: visibleQueueGroups,
      queueSessionId,
      queueLoadedSessionId,
      queueLoadFailure,
      queueProgress,
      queueSelectedGroup,
      queueSelectedFaces,
      queueAccepted,
      queueFollowup,
      queueFollowupDone,
      queueProofOnlyDuplicateCandidates: proofOnlyDuplicateCandidates,
      queueGallery,
      queueGalleryImage,
      queueReviewStats,
      queueQualityOnly: qualityOnly,
      queueEvent,
      queueEventDraft,
      queueDecisionPending: queueDecisionsPending[queueSessionId] || null,
    },
    actions: {
      refreshQueueCount,
      previewQueueSession: (id) => apiGet(`/api/queue-encounters?session_id=${encodeURIComponent(id)}&view=preview`, { dedupe: false }),
      scanQueueFiles,
      retryQueueAttachment: async () => {
        if (queueAttachment?.session_id !== queueSessionId
          || !["preparation_failed", "retryable"].includes(queueAttachment?.recovery_state)) return;
        const current = await apiGet(`/api/encounter?observation_id=${encodeURIComponent(queueAttachment.observation_id)}`, { dedupe: false });
        if (queueSessionIdRef.current !== queueSessionId) return;
        if (queueAttachment.recovery_state === "preparation_failed") {
          return scanQueuePath(queueAttachment.source_path, {
            targetObservationId: queueAttachment.observation_id,
            expectedRevision: current.revision, sessionId: queueSessionId,
            qualityOnly,
          });
        }
        const usable = queueEncounterMedia.filter((item) => !item.finalized_encounter && !item.excluded);
        if (!usable.length) throw new Error("No new media to attach. Cancel this draft or select new occurrence media.");
        await apiPost("/api/encounter-attach-media", {
          observation_id: queueAttachment.observation_id,
          expected_revision: current.revision,
          session_id: queueSessionId,
          media_ids: usable.map((item) => item.media_id),
        });
        await loadQueueGroups(queueSessionId);
      },
      cancelQueueAttachment: (attachment) => discardQueueSession(attachment.session_id, {
        dismissAttachment: attachment.recovery_state === "already_attached",
      }),
      planQueueEncounters: async (mediaGroups, regroup = {}) => {
        const payload = await apiPost("/api/queue-encounters-plan", { session_id: queueSessionId, media_groups: mediaGroups, ...regroup });
        if (queueSessionIdRef.current !== queueSessionId) return payload;
        setQueueEvent(null);
        if (regroup.detail_sources) {
          const prior = {};
          for (const source of queueEncounterReviews) {
            if (source.event_details_complete) continue;
            const draft = queueEventDraft?.reviewId === source.review_id ? queueEventDraft : regroupedDrafts[queueSessionId]?.[source.review_id];
            if (draft?.edited) prior[source.review_id] = draft;
          }
          const retained = {};
          payload.reviews.forEach((review, index) => {
            const draft = prior[regroup.detail_sources[index]];
            const requested = mediaGroups[index];
            if (draft && !review.event_details_complete && review.status === "IN_PROGRESS" && requested?.length === review.media.length &&
                review.media.every(photo => requested.includes(photo.media_id))) {
              retained[review.review_id] = { ...draft, reviewId: review.review_id };
            }
          });
          setRegroupedDrafts(current => ({ ...current, [queueSessionId]: retained }));
          setQueueEventDraft(null);
        }
        setQueueSelectedGroup(null);
        selectedGroupIdRef.current = "";
        setQueueSelectedGroupId("");
        resetQueueDecision();
        await loadQueueGroups(queueSessionId);
        return payload;
      },
      loadQueueGrouping: async () => {
        const payload = await loadQueueEncounters(queueSessionId);
        return { ...payload, reviews: payload.reviews.map(review => {
          const draft = queueEventDraft?.reviewId === review.review_id ? queueEventDraft : regroupedDrafts[queueSessionId]?.[review.review_id];
          return !review.event_details_complete && draft?.edited ? { ...review, event_details: eventToApi(draft) } : review;
        }) };
      },
      setQueueMediaExcluded: async (mediaId, excluded) => {
        const payload = await apiPost("/api/queue-media-selection", { session_id: queueSessionId, media_id: mediaId, excluded });
        setQueueEncounterMedia(payload.media || []);
        await loadQueueEncounters(queueSessionId);
      },
      completeQueueIdentities: async () => {
        const payload = await apiPost("/api/queue-encounter-identities-complete", { review_id: activeEncounter.review_id });
        setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      },
      reopenQueueIdentities: async () => {
        const { review } = await apiPost("/api/review-faces-reopen", { review_id: activeEncounter.review_id,
          session_id: activeEncounter.session_id, expected_review_revision: activeEncounter.revision });
        setQueueEncounterReviews(current => current.map(item => item.review_id === review.review_id ? review : item));
      },
      editQueueFace: async (snapshot, faceId, edit) => {
        if (queueDecisionBlocked()) throw new Error("Skip for now is still finishing. Save this change again when it is done.");
        const result = await apiPost("/api/review-face-edit", { ...edit, review_id: snapshot.review_id,
          session_id: snapshot.session_id, expected_review_revision: snapshot.revision, face_id: faceId });
        if (result.review) setQueueEncounterReviews(current => current.map(item => item.review_id === snapshot.review_id ? result.review : item));
        return result;
      },
      decideQueueRelation: async (firstRef, secondRef, disposition) => {
        const payload = await apiPost("/api/queue-encounter-relation", {
          review_id: activeEncounter.review_id, first_ref: firstRef, second_ref: secondRef, disposition,
        });
        setQueueEncounterReviews((current) => current.map((review) => review.review_id === payload.review.review_id ? payload.review : review));
      },
      dismissQueueReceipt: () => setQueueCompletion(null),
      completeQueueEncounter: async () => {
        const operationId = encounterCompletionIds[activeEncounter.review_id] || crypto.randomUUID();
        setEncounterCompletionIds((current) => ({ ...current, [activeEncounter.review_id]: operationId }));
        const payload = await apiPost("/api/queue-encounter-complete", {
          review_id: activeEncounter.review_id, operation_id: operationId,
          expected_review_revision: activeEncounter.revision,
        });
        await onGraphMutation?.(payload.result);
        await onEncounterCompleted?.(payload.result);
        await loadPeople({ dedupe: false });
        await loadQueueSessions(queueSessionId);
        setQueueSelectedGroup(null);
        selectedGroupIdRef.current = "";
        setQueueSelectedGroupId("");
        setQueueEvent(null);
        setQueueCompletion({
          title: activeEncounter.event_details?.event_occasion || "Event",
          participantIds: payload.result.participant_ids, observationId: payload.result.observation_id,
          attached: Boolean(activeEncounter.target_observation_id),
        });
        showToast(activeEncounter.target_observation_id ? "Media attached to the existing Event" : "Event finalized");
        return payload.result;
      },
      discardQueuePhoto: async (review, mediaId) => {
        if (queueDecisionBlocked()) throw new Error("Wait for the current decision to finish.");
        const result = await apiPost("/api/queue-photo-discard", {
          review_id: review.review_id, session_id: review.session_id,
          expected_review_revision: review.revision, media_id: mediaId,
        });
        if (queueSessionIdRef.current !== review.session_id) return;
        setQueueEncounterReviews(current => current.map(item => item.review_id === review.review_id ? result.review : item));
        setQueueSelectedGroup(null);
        selectedGroupIdRef.current = "";
        setQueueSelectedGroupId("");
        resetQueueDecision();
        await loadQueueSessions(review.session_id, { fresh: true });
      },
      discardQueueEncounter: async () => {
        await apiPost("/api/queue-encounter-discard", { review_id: activeEncounter.review_id });
        await loadQueueSessions(queueSessionId);
        setQueueSelectedGroup(null);
        selectedGroupIdRef.current = "";
        setQueueSelectedGroupId("");
        setQueueEvent(null);
      },
      setQueueQualityOnly: async (value) => {
        if (queueSessionId) {
          await apiPost("/api/queue-quality-policy", { session_id: queueSessionId, quality_only: value });
          await loadQueueGroups(queueSessionId);
        }
        setQualityOnly(value);
      },
      updateQueueEvent,
      confirmQueueEvent,
      queueDrop,
      cancelQueueProcessing,
      loadQueueGroups,
      loadQueueSessions,
      selectQueueSession,
      discardQueueSession,
      openQueueGroup,
      toggleQueueFace,
      selectAllQueueFaces,
      clearQueueFaces,
      queueAcceptExisting,
      queueNewPerson,
      queueSelectExisting,
      queueDiscard,
      discardQueueGroup,
      queueSkipGroup,
      queueResumeSkipped,
      queueRejectSuggestedMatch,
      loadQueuePeopleCandidates,
      updateQueueFollowup,
      confirmQueueFollowup,
      useQueueProofOnlyDuplicatePerson: useProofOnlyDuplicatePerson,
      createQueueAfterProofOnlyDuplicateCheck: createAfterProofOnlyDuplicateCheck,
      dismissQueueProofOnlyCheck: () => setProofOnlyDuplicateCandidates([]),
      clearQueueFollowupForm,
      openQueueGallery,
      setQueueGalleryImage: selectQueueGalleryImage,
      queueGalleryBack,
      closeQueueReview,
    },
  };
}

const emptyQueueReviewStats = {
  totalGroups: 0,
  totalFaces: 0,
  reviewedGroups: 0,
  processedFaces: 0,
  personsUpdated: 0,
  skippedGroups: 0,
  activities: [],
};

function normalizeQueueProgress(progress) {
  return {
    jobId: progress.jobId || progress.job_id,
    status: progress.status || "running",
    phase: progress.phase || "uploading",
    totalFiles: Number(progress.totalFiles ?? progress.total_files ?? 0),
    uploadedFiles: Number(progress.uploadedFiles ?? progress.uploaded_files ?? 0),
    totalImages: Number(progress.totalImages ?? progress.total_images ?? 0),
    imagesScanned: Number(progress.imagesScanned ?? progress.images_scanned ?? 0),
    facesDetected: Number(progress.facesDetected ?? progress.faces_detected ?? 0),
    embeddingsGenerated: Number(progress.embeddingsGenerated ?? progress.embeddings_generated ?? 0),
    groups: Number(progress.groups ?? 0),
    startedAt: progress.startedAt || progress.started_at || Date.now(),
    finishedAt: progress.finishedAt || progress.finished_at || null,
    elapsedSeconds: Number(progress.elapsedSeconds ?? progress.elapsed_seconds ?? 0),
    error: progress.error ? "The photos could not be processed. Check the files and try again." : "",
  };
}

function queueSessionSummary(sessionId, groups = [], sourcePath = "", createdAt = "") {
  return {
    session_id: sessionId,
    source_path: sourcePath,
    status: "pending",
    created_at: createdAt || new Date().toISOString(),
    group_count: groups.length,
    face_count: groups.reduce((total, group) => total + (group.faces?.length || 0), 0),
    pending_count: groups.filter((group) => group.status === "pending" && group.faces?.length).length,
    skipped_count: groups.filter((group) => group.status === "skipped" && group.faces?.length).length,
  };
}

function readableUploadError(error) {
  const message = String(error?.message || error || "Upload failed");
  if (message.includes("codec can't decode") || message.includes("Unknown endpoint")) {
    return "The app server was out of date. Reload the page and select the folder again.";
  }
  if (/failed to fetch|networkerror/i.test(message)) {
    return "The server connection was interrupted. Check that SentriFace is running, then try again.";
  }
  return message;
}
