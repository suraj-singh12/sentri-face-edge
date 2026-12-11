import { discardRestrictedCache, useRankCountry } from "./useProductProfile.js";
import { useCallback, useEffect, useRef, useState } from "react";

import { fileModifiedDay } from "../fileDates.js";
import { eventFromApi, eventToApi } from "../eventDraft.js";
import { NEW_PERSON_IMPORTANCE_OPTIONS } from "../constants.js";
import { clearFile, currentDateTimeParts, imageIdFromPath, isNewPersonSuggestion, requirePersonContract } from "../utils.js";
import { acceptedDecision, recognitionReviewReady, recognitionReviewState } from "../reviewState.js";
import { usePersistentState } from "./usePersistentState.js";
import { useFollowupDraft } from "./useFollowupDraft.js";

export function useRecognizeController({
  canReview = true,
  apiGet,
  apiPost,
  loadPeople,
  notifySkippedInputs,
  prepareImageFiles,
  showToast,
  uploadFile,
  onExistingPersonEnrolled,
  onGraphMutation,
}) {
  const rankCountry = useRankCountry();
  const cacheProjection = rankCountry ? null : discardRestrictedCache;
  const [recognition, setRecognition] = usePersistentState("sentriface.recognize.result", null, cacheProjection);
  const [selectedRecognitionFace, setSelectedRecognitionFace] = usePersistentState("sentriface.recognize.selectedFace", 1);
  const [recognitionGallery, setRecognitionGallery] = usePersistentState("sentriface.recognize.gallery", null, cacheProjection);
  const [recognitionGalleryImage, setRecognitionGalleryImage] = usePersistentState("sentriface.recognize.galleryImage", null);
  const decisions = recognition?.faceDecisions || {};
  const recognitionAcceptedFaces = (recognition?.faces || []).filter((face) => acceptedDecision(decisions[face.index])).map((face) => face.index);
  const [recognitionFollowup, setRecognitionFollowup] = useFollowupDraft("recognize", canReview, apiPost);
  const [recognitionFollowupDone, setRecognitionFollowupDone] = usePersistentState("sentriface.recognize.followupDone", false);
  const [recognitionTargetPerson, setRecognitionTargetPerson] = usePersistentState("sentriface.recognize.targetPerson", null, cacheProjection);
  const [qualityOnly, setQualityOnly] = usePersistentState("sentriface.recognize.qualityOnly", true);
  const [eventDraft, setEventDraft] = usePersistentState("sentriface.recognize.eventDraft", null);
  const [recognitionCompletion, setRecognitionCompletion] = useState(null);
  const [proofOnlyDuplicateCandidates, setProofOnlyDuplicateCandidates] = useState([]);
  const [checkingPhoto, setCheckingPhoto] = useState(null);
  const recognizeFileRef = useRef(null);
  const recognitionRequestRef = useRef(null);
  const reviewReadGeneration = useRef(0);

  const beginRecognitionEvent = () => {
    if (!canReview || !recognition?.faces?.length || recognition.encounterMetadata || eventDraft) return;
    const { date } = currentDateTimeParts();
    setEventDraft({
      date, time: "", endTime: "", timePrecision: "unknown",
      placeSeen: "", eventOccasion: "", eventContext: "unknown",
      eventNotes: "", eventMentionedPersonIds: [],
    });
  };

  const applyReview = useCallback((review) => {
    ++reviewReadGeneration.current;
    const staged = recognitionReviewState(review);
    setRecognition((current) => {
      if (current?.reviewId !== review.review_id) return current;
      const next = { ...current, ...staged };
      if (review.phase) next.eventReview = review;
      if (review.event_details_complete) next.encounterMetadata = eventFromApi(review.event_details);
      return next;
    });
  }, [setRecognition]);
  useEffect(() => {
    if (!canReview || !recognition?.reviewId) return;
    let active = true;
    const generation = reviewReadGeneration.current;
    apiGet(`/api/photo-review?view=event&review_id=${encodeURIComponent(recognition.reviewId)}`, { dedupe: false })
      .then((review) => {
        if (!active || generation !== reviewReadGeneration.current) return;
        if (review.status === "COMPLETED" && review.observation_id) {
          setRecognitionCompletion({
            title: review.event_details?.event_occasion || "Event",
            participantIds: review.participant_ids,
            observationId: review.observation_id,
          });
          setRecognition(null);
          setEventDraft(null);
          setRecognitionFollowup(null);
          setRecognitionTargetPerson(null);
          return;
        }
        applyReview(review);
      }).catch(() => {});
    return () => { active = false; };
  }, [canReview, recognition?.reviewId, apiGet, applyReview, setRecognition, setEventDraft, setRecognitionFollowup, setRecognitionTargetPerson]);

  const applyRecognition = useCallback((payload, path, file) => {
    setRecognitionCompletion(null);
    setRecognition({
      inputPath: path,
      fileDay: fileModifiedDay(file),
      reviewId: payload.review_id,
      completionOperationId: crypto.randomUUID(),
      faces: payload.faces || [],
      metrics: payload.metrics,
    });
    setSelectedRecognitionFace(payload.faces?.[0]?.index || 1);
    setRecognitionGallery(null);
    setRecognitionGalleryImage(null);
    setRecognitionFollowup(null);
    setProofOnlyDuplicateCandidates([]);
    setRecognitionFollowupDone(false);
    setEventDraft(null);
  }, [setRecognition, setSelectedRecognitionFace, setRecognitionGallery, setRecognitionGalleryImage, setRecognitionFollowup, setRecognitionFollowupDone, setEventDraft]);

  const cancelPhotoCheck = () => {
    recognitionRequestRef.current = null;
    setCheckingPhoto(null);
  };

  const recognizeLoadedImage = useCallback(async (selection) => {
    const file = selection instanceof File ? selection : recognizeFileRef.current?.files?.[0];
    if (!file || recognitionRequestRef.current) return;
    const request = Symbol("photo check");
    recognitionRequestRef.current = request;
    const active = () => recognitionRequestRef.current === request;
    let path;
    try {
      setCheckingPhoto("Preparing the photograph…");
      const prepared = await prepareImageFiles([file], "recognize");
      if (!active()) return;
      clearFile(recognizeFileRef);
      if (!prepared.validFiles.length) {
        notifySkippedInputs(prepared.rejected.length, 0);
        return;
      }
      const upload = await uploadFile(prepared.validFiles[0]);
      path = upload.path;
      if (!active()) return;
      notifySkippedInputs(prepared.rejected.length + upload.rejectedFiles, upload.uploadedFiles);
      if (!path) return;
      setCheckingPhoto("Finding faces and comparing them with People…");
      // Let a synchronous server check return its review ID even after Cancel.
      // This lets the owning check release its staging through the existing writer.
      const payload = await apiPost("/api/recognize", { path, quality_only: qualityOnly }, { timeoutMs: 10 * 60 * 1000 });
      if (!active()) {
        if (payload.review_id && canReview) await apiPost("/api/photo-review-cancel", { review_id: payload.review_id });
        return;
      }
      applyRecognition(payload, path, file);
      path = null;
    } finally {
      if (active()) {
        recognitionRequestRef.current = null;
        setCheckingPhoto(null);
      }
      if (path) await apiPost("/api/upload-file-discard", { path }, { silent: true });
    }
  }, [apiPost, applyRecognition, canReview, notifySkippedInputs, prepareImageFiles, qualityOnly, uploadFile]);

  const recognitionAccept = async (requestedFaceIndex, forceBadQuality = false, selectedPerson = null) => {
    const faceIndex = requestedFaceIndex || selectedRecognitionFace;
    const face = recognition?.faces?.find((item) => item.index === faceIndex);
    const best = selectedPerson || face?.matches?.[0];
    if (!recognition?.inputPath || !best || isNewPersonSuggestion(best)) return;
    setSelectedRecognitionFace(faceIndex);
    setRecognitionGallery(null);
    setRecognitionGalleryImage(null);
    if (best.is_duplicate) {
      openRecognitionFollowup({ name: best.name, personId: best.person_id, embeddingId: best.embedding_ids[0], decision: "duplicate", faceIndex, faceBox: face.box, forceBadQuality, conflictAcknowledged: Boolean(best.conflict_acknowledged) });
      showToast(`Duplicate image of ${best.name}`);
      return;
    }
    openRecognitionFollowup({ name: best.name, personId: best.person_id, decision: "existing", action: "existing", faceIndex, faceBox: face.box, forceBadQuality, conflictAcknowledged: Boolean(best.conflict_acknowledged) });
  };

  const enrollTargetFace = (faceIndex, forceBadQuality = false, conflictAcknowledged = false) => {
    // Explicit operator target is a Person contract, not a scored proposal.
    const target = recognitionTargetPerson;
    const face = recognition?.faces?.find((item) => item.index === faceIndex);
    if (!target?.person_id || !face) return;
    openRecognitionFollowup({ name: target.name, personId: target.person_id,
      decision: "existing", action: "existing", faceIndex, faceBox: face.box, forceBadQuality, conflictAcknowledged });
  };

  const recognitionNew = async (requestedFaceIndex, forceBadQuality = false) => {
    const faceIndex = requestedFaceIndex || selectedRecognitionFace;
    const face = recognition?.faces?.find((item) => item.index === faceIndex);
    if (!recognition?.inputPath || !face) return;
    setSelectedRecognitionFace(faceIndex);
    setRecognitionGallery(null);
    setRecognitionGalleryImage(null);
    openRecognitionFollowup({ name: "", personId: "", decision: "new", action: "new", faceIndex, faceBox: face.box, forceBadQuality });
  };

  const selectRecognitionFace = (faceIndex) => {
    setSelectedRecognitionFace(faceIndex);
    setRecognitionGallery(null);
    setRecognitionGalleryImage(null);
  };

  const loadRecognitionPeopleCandidates = async (faceIndex) => {
    const face = recognition?.faces?.find((item) => item.index === faceIndex);
    if (!recognition?.inputPath || !face) return { candidates: [] };
    return apiPost("/api/recognition-person-candidates", {
      path: recognition.inputPath,
      face_index: faceIndex,
      face_box: face.box,
      quality_only: qualityOnly,
    });
  };

  const recognitionClear = async () => {
    cancelPhotoCheck();
    if (canReview && recognition?.reviewId) {
      await apiPost("/api/photo-review-cancel", { review_id: recognition.reviewId });
    }
    if (recognition?.inputPath) {
      await apiPost("/api/upload-file-discard", { path: recognition.inputPath });
    }
    clearFile(recognizeFileRef);
    setRecognition(null);
    setSelectedRecognitionFace(1);
    setRecognitionGallery(null);
    setRecognitionGalleryImage(null);
    setRecognitionFollowup(null);
    setProofOnlyDuplicateCandidates([]);
    setRecognitionFollowupDone(false);
    setEventDraft(null);
  };


  const cancelExistingPersonEnrollment = async () => {
    await recognitionClear();
    setRecognitionTargetPerson(null);
  };

  const updateRecognitionFollowup = (field, value) => {
    setRecognitionFollowup((current) => current ? { ...current, [field]: value } : current);
  };

  const updateRecognitionEvent = (field, value) => {
    setEventDraft((current) => current ? { ...current, [field]: value } : current);
  };

  const confirmRecognitionEvent = async (event, values = eventDraft, snapshot) => {
    event.preventDefault();
    if (!values || !recognition) return;
    const { review } = await apiPost("/api/queue-encounter-event", {
      review_id: snapshot?.review_id || recognition.reviewId, expected_review_revision: snapshot?.revision,
      event_details: eventToApi(values),
    });
    applyReview(review);
    setEventDraft(null);
  };

  const clearRecognitionFollowupForm = () => {
    const { date, time } = currentDateTimeParts();
    setRecognitionFollowup((current) => current ? {
      ...current,
      date: current.encounterLocked ? current.date : date,
      time: current.encounterLocked ? current.time : time,
      timePrecision: current.encounterLocked ? current.timePrecision : "exact",
      endTime: current.encounterLocked ? current.endTime : "",
      rank: "",
      placeSeen: current.encounterLocked ? current.placeSeen : "",
      eventOccasion: current.encounterLocked ? current.eventOccasion : "",
      eventContext: current.encounterLocked ? current.eventContext : "unknown",
      eventNotes: current.encounterLocked ? current.eventNotes : "",
      country: "",
      importance: current.action === "new" ? NEW_PERSON_IMPORTANCE_OPTIONS[1] : "",
      addedBy: "",
      notes: "",
      mentionedPersonIds: [],
      name: current.action === "new" ? "" : current.name,
    } : current);
    setRecognitionFollowupDone(false);
  };

  // Issue #122 B1: `overrides` carries a just-confirmed temporary name before state settles.
  const confirmRecognitionFollowup = async (event, createAnyway = false, overrides = null) => {
    event.preventDefault();
    if (!recognitionFollowup || !recognition?.reviewId) return;
    const followup = overrides ? { ...recognitionFollowup, ...overrides } : recognitionFollowup;
    const addFaceOnly = Boolean(recognitionTargetPerson);
    if (followup.action === "new" && !addFaceOnly && !createAnyway) {
      const duplicateCheck = await apiPost("/api/proof-only-duplicate-check", {
        review_id: recognition.reviewId,
        face_id: `face-${followup.faceIndex}`,
      });
      if (duplicateCheck.candidates?.length) {
        setProofOnlyDuplicateCandidates(duplicateCheck.candidates);
        return;
      }
    }
    const review = await apiPost("/api/photo-review-decision", {
      view: addFaceOnly ? undefined : "event",
      review_id: recognition.reviewId,
      face_id: `face-${followup.faceIndex}`,
      decision: followup.action === "new"
        ? "ACCEPT_NEW_PERSON"
        : "ACCEPT_EXISTING_PERSON",
      person_id: followup.action === "new" ? undefined : followup.personId,
      new_person_name: followup.action === "new" ? followup.name : undefined,
      new_person_metadata: followup.action === "new" ? {
        ...(rankCountry ? { rank: followup.rank || "", country: followup.country || "" } : {}),
        importance: followup.importance || "",
        added_by: followup.addedBy || "",
      } : undefined,
      notes: addFaceOnly ? "" : followup.notes,
      mentioned_person_ids: addFaceOnly ? [] : followup.mentionedPersonIds || [],
      recognition_detail: addFaceOnly ? {
        embedding_state: recognition?.faces?.find((face) => face.index === followup.faceIndex)?.quality?.status === "bad"
          ? (followup.forceBadQuality ? "POOR_ACCEPTED" : "PROOF_ONLY")
          : "GOOD",
      } : {
        image_id: followup.imageId,
        image_path: recognition.inputPath,
        name: followup.name,
        decision: followup.decision,
        date: followup.date,
        time: followup.time,
        time_precision: followup.timePrecision,
        end_time: followup.endTime,
        event_context: followup.eventContext,
        event_notes: followup.eventNotes,
        event_mentioned_person_ids: followup.eventMentionedPersonIds || [],
        ...(rankCountry ? { rank: followup.rank, country: followup.country } : {}),
        importance: followup.importance,
        place_seen: followup.placeSeen,
        event_occasion: followup.eventOccasion,
        added_by: followup.addedBy,
        embedding_state: recognition?.faces?.find((face) => face.index === followup.faceIndex)?.quality?.status === "bad"
          ? (followup.forceBadQuality ? "POOR_ACCEPTED" : "PROOF_ONLY")
          : "GOOD",
        proof_only_duplicate_override: createAnyway,
      },
    });
    if (!addFaceOnly && !recognition?.encounterMetadata) setRecognition((current) => current ? ({
      ...current,
      encounterMetadata: {
        date: followup.date,
        time: followup.time,
        timePrecision: followup.timePrecision,
        endTime: followup.endTime,
        placeSeen: followup.placeSeen,
        eventOccasion: followup.eventOccasion,
        eventContext: followup.eventContext,
        eventNotes: followup.eventNotes,
        eventMentionedPersonIds: followup.eventMentionedPersonIds || [],
      },
    }) : current);
    setRecognitionFollowupDone(true);
    setRecognitionFollowup(null);
    setProofOnlyDuplicateCandidates([]);
    applyReview(review);
    if (addFaceOnly) {
      // Standalone enrollment explicitly selects this face; other detections
      // are not sightings or enrollment targets. Finalize through the existing
      // enrollment command, with durable negative decisions for those faces.
      for (const other of review.faces || []) {
        if (other.face_id !== `face-${followup.faceIndex}`) {
          applyReview(await apiPost("/api/photo-review-decision", { review_id: review.review_id, face_id: other.face_id, decision: "EXCLUDE" }));
        }
      }
      await finalizeRecognitionReview();
      return;
    }
  };

  const useProofOnlyDuplicatePerson = (candidate) => {
    setProofOnlyDuplicateCandidates([]);
    setRecognitionFollowup((current) => current ? {
      ...current, action: "existing", decision: "existing",
      personId: candidate.person_id, name: candidate.name,
      rank: candidate.metadata?.rank || "", country: candidate.metadata?.country || "",
    } : current);
  };

  const createAfterProofOnlyDuplicateCheck = () => {
    setProofOnlyDuplicateCandidates([]);
    return confirmRecognitionFollowup({ preventDefault() {} }, true);
  };

  const setRecognitionFaceDecision = async (decision, faceIndex = selectedRecognitionFace) => {
    if (!recognition?.reviewId) return;
    const review = await apiPost("/api/photo-review-decision", {
      review_id: recognition.reviewId,
      face_id: `face-${faceIndex}`,
      view: "event",
      decision,
    });
    applyReview(review);
  };

  const finalizeRecognitionReview = async () => {
    const result = await apiPost("/api/photo-review-complete", {
      review_id: recognition.reviewId,
      operation_id: recognition.completionOperationId,
      expected_review_revision: recognition.eventReview?.revision,
      source: recognitionTargetPerson ? "add-face-review" : "check-photo",
      target_person_id: recognitionTargetPerson?.person_id,
    });
    await onGraphMutation?.(result);
    await loadPeople({ dedupe: false });
    if (recognitionTargetPerson?.person_id) {
      await onExistingPersonEnrolled?.(recognitionTargetPerson.person_id);
    }
    if (!recognitionTargetPerson) {
      setRecognitionCompletion({ title: recognition.encounterMetadata?.eventOccasion, participantIds: result.participant_ids, observationId: result.observation_id });
    }
    showToast("Review completed");
    setRecognitionTargetPerson(null);
    setEventDraft(null);
    setRecognition(null);
    setRecognitionFollowup(null);
  };

  const completeRecognitionReview = async () => {
    if (!recognition?.reviewId || !recognitionReviewReady(recognition.faces, decisions)) return;
    await finalizeRecognitionReview();
  };

  const reviewRecognitionIdentities = async () => {
    if (!recognitionReviewReady(recognition.faces, decisions)) return;
    // Older in-progress Check drafts kept Event metadata on their accepted face decisions.
    if (!recognition.eventReview?.event_details_complete) {
      await apiPost("/api/queue-encounter-event", {
        review_id: recognition.reviewId, event_details: eventToApi(recognition.encounterMetadata),
      });
    }
    const { review } = await apiPost("/api/queue-encounter-identities-complete", { review_id: recognition.reviewId });
    applyReview(review);
  };

  const reopenRecognitionIdentities = async () => {
    const { review } = await apiPost("/api/review-faces-reopen", { review_id: recognition.reviewId,
      expected_review_revision: recognition.eventReview.revision });
    applyReview(review);
  };

  const decideRecognitionRelation = async (firstRef, secondRef, disposition) => {
    const { review } = await apiPost("/api/queue-encounter-relation", {
      review_id: recognition.reviewId, first_ref: firstRef, second_ref: secondRef, disposition,
    });
    applyReview(review);
  };

  const openRecognitionGallery = async (personId, { inspectOnly = false } = {}) => {
    if (!personId) return;
    const payload = await apiGet(`/api/person?person_id=${encodeURIComponent(personId)}&view=effective`, { dedupe: false });
    requirePersonContract(payload.person);
    if (!inspectOnly) setRecognitionGallery(payload);
    return payload;
  };

  const recognitionSelectExisting = () => {
    setRecognitionFollowup(null);
    setRecognitionFollowupDone(false);
  };

  const recognitionGalleryBack = () => {
    setRecognitionGallery(null);
  };

  const selectRecognitionGalleryImage = (path) => {
    const embedding = recognitionGallery?.embeddings?.find((record) => (
      record.source_image === path || record.crop_path === path
    ));
    setRecognitionGalleryImage(embedding?.source_image || path);
  };

  function openRecognitionFollowup({ name, personId, embeddingId, decision, action, faceIndex, faceBox, forceBadQuality = false, conflictAcknowledged = false }) {
    const { date, time } = currentDateTimeParts();
    setRecognitionFollowup({
      date: recognition?.encounterMetadata?.date || date,
      time: recognition?.encounterMetadata?.time ?? time,
      timePrecision: recognition?.encounterMetadata?.timePrecision || "exact",
      endTime: recognition?.encounterMetadata?.endTime || "",
      rank: "",
      placeSeen: recognition?.encounterMetadata?.placeSeen || "",
      eventOccasion: recognition?.encounterMetadata?.eventOccasion || "",
      eventContext: recognition?.encounterMetadata?.eventContext || "unknown",
      eventNotes: recognition?.encounterMetadata?.eventNotes || "",
      eventMentionedPersonIds: recognition?.encounterMetadata?.eventMentionedPersonIds || [],
      encounterLocked: Boolean(recognition?.encounterMetadata),
      country: "",
      importance: action === "new" ? NEW_PERSON_IMPORTANCE_OPTIONS[1] : "",
      addedBy: "",
      notes: "",
      mentionedPersonIds: [],
      name,
      personId,
      embeddingId,
      imageId: `${imageIdFromPath(recognition?.inputPath || "")}#face-${String(faceIndex).padStart(2, "0")}`,
      faceIndex,
      faceBox,
      forceBadQuality,
      conflictAcknowledged,
      decision,
      action,
      identityOperationId: crypto.randomUUID(),
    });
    setRecognitionFollowupDone(false);
  }

  return {
    state: {
      recognition,
      checkingPhoto,
      selectedRecognitionFace,
      recognitionGallery,
      recognitionGalleryImage,
      recognitionAcceptedFaces,
      recognitionFaceDecisions: decisions,
      recognitionReviewReady: recognitionReviewReady(recognition?.faces || [], decisions),
      recognitionFollowup,
      recognitionFollowupDone,
      recognitionProofOnlyDuplicateCandidates: proofOnlyDuplicateCandidates,
      recognitionTargetPerson,
      recognitionQualityOnly: qualityOnly,
      recognitionEventDraft: eventDraft,
      recognitionCompletion,
    },
    refs: { recognizeFileRef },
    actions: {
      recognizeLoadedImage,
      cancelPhotoCheck,
      dismissRecognitionReceipt: () => setRecognitionCompletion(null),
      setRecognitionQualityOnly: setQualityOnly,
      updateRecognitionEvent,
      beginRecognitionEvent,
      confirmRecognitionEvent,
      recognitionAccept,
      enrollTargetFace,
      recognitionNew,
      recognitionSelectExisting,
      recognitionClear,
      cancelExistingPersonEnrollment,
      selectRecognitionFace,
      loadRecognitionPeopleCandidates,
      openRecognitionGallery,
      setRecognitionGalleryImage: selectRecognitionGalleryImage,
      recognitionGalleryBack,
      updateRecognitionFollowup,
      confirmRecognitionFollowup,
      useProofOnlyDuplicatePerson,
      createAfterProofOnlyDuplicateCheck,
      dismissRecognitionProofOnlyCheck: () => setProofOnlyDuplicateCandidates([]),
      skipRecognitionFace: (faceIndex) => setRecognitionFaceDecision("SKIP", faceIndex),
      discardRecognitionFace: (faceIndex) => setRecognitionFaceDecision("EXCLUDE", faceIndex),
      completeRecognitionReview,
      reviewRecognitionIdentities,
      reopenRecognitionIdentities,
      editRecognitionFace: async (snapshot, faceId, edit) => {
        const result = await apiPost("/api/review-face-edit", { ...edit, review_id: snapshot.review_id,
          expected_review_revision: snapshot.revision, face_id: faceId });
        if (result.review) applyReview(result.review);
        return result;
      },
      decideRecognitionRelation,
      clearRecognitionFollowupForm,
    },
  };
}
