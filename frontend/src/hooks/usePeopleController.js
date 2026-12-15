import { useRankCountry } from "./useProductProfile.js";
import { useCallback, useEffect, useRef, useState } from "react";

import { requirePersonContract } from "../utils.js";
import {
  graphNodeNavigation,
  graphRevisionChanged,
  invalidatePersonGraphSnapshot,
  personGraphEntryMode,
  requirePersonGraphContract,
} from "../utils/personGraph.js";

function operationId() {
  return globalThis.crypto?.randomUUID?.()
    || "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (character) => {
      const value = Math.floor(Math.random() * 16);
      return (character === "x" ? value : (value & 0x3) | 0x8).toString(16);
    });
}

function isUnknownPerson(error, personId) {
  return error.status === 400 && error.code === "invalid_input" && error.message === `Unknown person: ${personId}`;
}

export function usePeopleController({
  activeView,
  apiGet,
  apiPost,
  uploadFile,
  loadPeople,
  loadDeletedFaces,
  guarded,
  showToast,
  onWorldMutation,
}) {
  const rankCountry = useRankCountry();
  const [peopleGallery, setPeopleGallery] = useState(null);
  const [peopleProfileHistory, setPeopleProfileHistory] = useState([]);
  const profileRequestRef = useRef(0);
  const galleryRef = useRef(peopleGallery);
  galleryRef.current = peopleGallery;
  const [peopleGalleryImage, setPeopleGalleryImage] = useState(null);
  const [personGraph, setPersonGraph] = useState({
    personId: null,
    data: null,
    active: false,
    invalidated: false,
    pendingRevision: null,
    loading: false,
    error: null,
  });
  const graphRequestRef = useRef(0);
  const personGraphRef = useRef(personGraph);
  const previousActiveViewRef = useRef(activeView);
  personGraphRef.current = personGraph;

  const loadPerson = async (personId, archived = false, { silent = false } = {}) => {
    const payload = await apiGet(
      `/api/person?person_id=${encodeURIComponent(personId)}&view=${archived ? "raw" : "effective"}${archived ? "&include_archived=1" : ""}`,
      { dedupe: false, silent },
    );
    requirePersonContract(payload.person);
    return payload;
  };

  const peopleOpen = async (personId, options = {}) => {
    if (!personId) return;
    const generation = ++profileRequestRef.current;
    const isCurrent = () => generation === profileRequestRef.current && options.isCurrent?.() !== false;
    let profile;
    try {
      profile = await loadPerson(personId, Boolean(options.archived), { silent: Boolean(options.merged) });
    } catch (error) {
      if (!options.merged || !isUnknownPerson(error, personId)) throw error;
      if (isCurrent()) showToast("The surviving profile is no longer available.", "yellow");
      return false;
    }
    if (!isCurrent()) return false;
    if (options.keepHistory === false) {
      setPeopleProfileHistory([]);
    } else if (peopleGallery && peopleGallery.person.person_id !== profile.person.person_id) {
      setPeopleProfileHistory(current => {
        const existing = current.findIndex(item => item.person.person_id === profile.person.person_id);
        return existing >= 0 ? current.slice(0, existing) : [...current, peopleGallery];
      });
    }
    setPeopleGallery(profile);
    setPeopleGalleryImage(null);
    return profile;
  };

  const refreshPeopleProfile = async (personId) => {
    const generation = profileRequestRef.current;
    const archived = galleryRef.current?.person?.lifecycle_status === "ARCHIVED";
    const payload = await loadPerson(personId, archived);
    if (generation === profileRequestRef.current) {
      setPeopleGallery((current) => current?.person?.person_id === personId ? payload : current);
    }
    return payload;
  };

  const loadPersonGraph = useCallback(async (personId, { preserve = false } = {}) => {
    if (!personId) return null;
    const requestId = graphRequestRef.current + 1;
    graphRequestRef.current = requestId;
    setPersonGraph((current) => ({
      personId,
      data: preserve && current.personId === personId ? current.data : null,
      active: true,
      invalidated: false,
      pendingRevision: null,
      loading: true,
      error: null,
    }));
    try {
      const payload = requirePersonGraphContract(await apiGet(
        `/api/person-graph?person_id=${encodeURIComponent(personId)}`,
        { dedupe: false },
      ));
      if (graphRequestRef.current === requestId) {
        setPersonGraph({
          personId,
          data: payload,
          active: true,
          invalidated: false,
          pendingRevision: null,
          loading: false,
          error: null,
        });
      }
      return payload;
    } catch (error) {
      if (graphRequestRef.current === requestId) {
        setPersonGraph((current) => ({ ...current, loading: false, error }));
      }
      throw error;
    }
  }, [apiGet]);

  const closePersonGraph = useCallback(() => {
    graphRequestRef.current += 1;
    setPersonGraph((current) => ({ ...current, active: false, loading: false, error: null }));
  }, []);

  const invalidatePersonGraph = useCallback(async (mutation = null) => {
    graphRequestRef.current += 1;
    setPersonGraph((current) => invalidatePersonGraphSnapshot(current, mutation));
    const gallery = galleryRef.current;
    if (gallery) {
      const generation = profileRequestRef.current;
      if (mutation?.person_id === gallery.person.person_id && mutation?.lifecycle_status === "DELETED") {
        setPeopleGallery(null);
      } else {
        const archived = (mutation?.person_id === gallery.person.person_id ? mutation.lifecycle_status : gallery.person.lifecycle_status) === "ARCHIVED";
        const profile = await loadPerson(gallery.person.person_id, archived);
        if (generation === profileRequestRef.current) {
          setPeopleGallery(current => current?.person.person_id === gallery.person.person_id ? profile : current);
        }
      }
    }
    await onWorldMutation?.(mutation);
  }, [onWorldMutation, apiGet]);

  const openPersonGraph = useCallback(async (personId) => {
    if (!personId) return null;
    const cached = personGraphRef.current;
    if (personGraphEntryMode(cached, personId) === "LOAD") {
      return loadPersonGraph(personId);
    }

    const requestId = graphRequestRef.current + 1;
    graphRequestRef.current = requestId;
    setPersonGraph((current) => ({ ...current, active: true, loading: true, error: null }));
    try {
      const revision = await apiGet(
        `/api/graph-revision?current_revision=${encodeURIComponent(cached.data.graph_revision)}`,
        { dedupe: false, silent: true },
      );
      if (graphRequestRef.current !== requestId) return null;
      if (
        revision.stale
        || graphRevisionChanged(cached.data.graph_revision, revision.graph_revision)
      ) {
        return loadPersonGraph(personId);
      }
      setPersonGraph((current) => ({
        ...current,
        active: true,
        invalidated: false,
        pendingRevision: null,
        loading: false,
        error: null,
      }));
      return cached.data;
    } catch (error) {
      if (graphRequestRef.current === requestId) {
        setPersonGraph((current) => ({ ...current, loading: false, error }));
      }
      throw error;
    }
  }, [apiGet, loadPersonGraph]);

  const refreshPersonGraph = useCallback(async () => {
    if (!personGraph.personId) return null;
    return loadPersonGraph(personGraph.personId, { preserve: true });
  }, [loadPersonGraph, personGraph.personId]);

  const openPersonGraphNode = useCallback(async (node) => {
    const navigation = graphNodeNavigation(node);
    if (!navigation.allowed) {
      showToast(navigation.restriction, "yellow", { title: "Graph access restricted" });
      return false;
    }
    await openPersonGraph(navigation.personId);
    return true;
  }, [openPersonGraph, showToast]);

  useEffect(() => {
    const previousView = previousActiveViewRef.current;
    previousActiveViewRef.current = activeView;
    if (activeView !== "people" || previousView === "people") return;
    const cached = personGraphRef.current;
    if (cached.active && cached.personId && cached.data) {
      openPersonGraph(cached.personId).catch((error) => console.error(error));
    }
  }, [activeView, openPersonGraph]);

  const createIdentifiedPerson = async (values) => {
    const payload = await apiPost("/api/person-create", {
      name: values.name,
      ...(rankCountry ? { rank: values.rank, country: values.country } : {}),
      importance: values.importance,
      tags: values.tags || [],
      seen_date: values.date,
      seen_time: values.time,
      place_seen: values.placeSeen,
      event_occasion: values.eventOccasion,
      added_by: values.addedBy,
      operation_id: operationId(),
    });
    let graphMutation = payload;
    if ((values.notes || "").trim() || (values.mentionedPersonIds || []).length) {
      graphMutation = await apiPost("/api/person-notes", {
        person_id: payload.person.person_id,
        notes: values.notes || "",
        expected_previous_notes: "",
        mentioned_person_ids: values.mentionedPersonIds || [],
        operation_id: operationId(),
      });
    }
    await invalidatePersonGraph(graphMutation);
    await loadPeople({ dedupe: false });
    showToast("Person created");
    return (await loadPerson(payload.person.person_id)).person;
  };

  const savePeopleProfile = async (values) => {
    let result;
    try {
      result = await apiPost("/api/person-update", {
        person_id: values.personId,
        name: values.name,
        ...(rankCountry ? { rank: values.rank || undefined, country: values.country || undefined } : {}),
        importance: values.importance,
        tags: values.tags || [],
        operation_id: operationId(),
      }, { silent: true });
    } catch (error) {
      if (error.reason !== "placeholder_name_taken") {
        showToast(error.message || "Person details could not be saved.", "red", { title: "Nothing was saved" });
      }
      throw error;
    }
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    await refreshPeopleProfile(values.personId);
    showToast("Person details updated");
    return true;
  };

  const savePersonNotes = async (personId, notes, expectedPreviousNotes, mentionedPersonIds = []) => {
    const payload = await apiPost("/api/person-notes", {
      person_id: personId,
      notes,
      expected_previous_notes: expectedPreviousNotes,
      mentioned_person_ids: mentionedPersonIds,
      operation_id: operationId(),
    });
    if (!payload.updated) return { updated: false, notes: payload.notes };
    await invalidatePersonGraph(payload);
    await loadPeople({ dedupe: false });
    const refreshed = await refreshPeopleProfile(personId);
    showToast("Notes saved");
    return {
      updated: true,
      notes: refreshed.profile_note?.content || "",
      mentioned_person_ids: refreshed.profile_note?.mentioned_person_ids || [],
    };
  };

  const setFavorite = async (personId, favorite) => {
    const requestId = operationId();
    await apiPost("/api/person-preferences", {
      person_id: personId,
      favorite,
      operation_id: requestId,
    });
    await loadPeople({ dedupe: false });
    if (peopleGallery?.person?.effective_person_id === personId) await refreshPeopleProfile(personId);
    showToast(favorite ? "Added to favorites" : "Removed from favorites");
  };

  const copyPeopleId = async (personId) => {
    if (!navigator.clipboard?.writeText) throw new Error("Clipboard access is unavailable.");
    await navigator.clipboard.writeText(personId);
    showToast("Person ID copied");
  };

  const setRepresentativePhoto = async (personId, embeddingId) => {
    const requestId = operationId();
    const result = await apiPost("/api/person-preferences", {
      person_id: personId,
      representative_embedding_id: embeddingId,
      operation_id: requestId,
    });
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    await refreshPeopleProfile(personId);
    showToast("Profile photo updated");
  };

  const archivePerson = async (personId) => {
    const result = await apiPost("/api/person-archive", {
      person_id: personId,
      operation_id: operationId(),
    });
    await invalidatePersonGraph(result);
    setPeopleGallery(null);
    setPeopleGalleryImage(null);
    await loadPeople({ dedupe: false });
    showToast("Person moved to Archived. A database backup was created first.");
  };

  const restorePerson = async (personId, { openProfile = true } = {}) => {
    let result;
    try {
      result = await apiPost("/api/person-restore", {
        person_id: personId,
        operation_id: operationId(),
      });
    } catch (error) {
      if (!["person_recovery_expired", "person_restore_stale"].includes(error.reason)) throw error;
      await loadPeople({ dedupe: false });
      if (galleryRef.current?.person?.person_id === personId) {
        const profile = await loadPerson(personId, true);
        setPeopleGallery((current) => current?.person?.person_id === personId ? profile : current);
      }
      return null;
    }
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    if (openProfile) setPeopleGallery(await loadPerson(result.person_id || personId));
    showToast(
      result.previous_lifecycle_status === "DELETED" ? "Restored from Bin. This person is active again." : "Person restored",
      "teal",
      { title: "Person restored" },
    );
    return result;
  };

  const permanentlyDeletePerson = async (personId) => {
    const result = await apiPost("/api/person-purge", {
      person_id: personId,
      operation_id: operationId(),
    });
    await invalidatePersonGraph(result);
    setPeopleGallery(null);
    setPeopleGalleryImage(null);
    await loadPeople({ dedupe: false });
    await loadDeletedFaces({ dedupe: false });
    showToast(
      `${result.person_name || "This person"} moved to Bin. Their history is kept. You can restore them from Bin for 30 days. A safety backup was created first.`,
      "teal",
      { title: "Person deleted", autoClose: 9000 },
    );
    return result;
  };

  const previewMergePeople = (sourcePersonId, targetPersonId) =>
    apiPost("/api/person-merge-preview", {
      source_person_id: sourcePersonId,
      target_person_id: targetPersonId,
    }, { silent: true });

  const mergePeople = async (sourcePersonId, targetPersonId, preview) => {
    const result = await apiPost("/api/person-merge", {
      source_person_id: sourcePersonId,
      target_person_id: targetPersonId,
      operation_id: operationId(),
      conflict_resolutions: preview.proposed_conflict_resolutions,
    }, { silent: true });
    await invalidatePersonGraph(result);
    setPeopleGallery(null);
    setPeopleGalleryImage(null);
    await loadPeople({ dedupe: false });
    showToast("People merged; history and provenance were preserved");
    return result;
  };

  const previewPersonPhotoMove = async (embeddingId, targetPersonId) => {
    const preview = await apiPost("/api/person-photo-move-preview", {
      embedding_id: embeddingId,
      target_person_id: targetPersonId,
    }, { silent: true });
    return { ...preview, operationId: operationId() };
  };

  const movePersonPhoto = async (personId, embeddingId, targetPersonId, preview, decisions) => {
    const result = await apiPost("/api/person-photo-move", {
      embedding_id: embeddingId,
      target_person_id: targetPersonId,
      operation_id: preview.operationId,
      relation_resolution: { revision: preview.revision, decisions },
    }, { silent: true });
    await invalidatePersonGraph(result);
    await refreshPeopleProfile(personId);
    await loadPeople({ dedupe: false });
    showToast("Face ownership corrected");
    return result;
  };

  const deletePersonPhoto = async (personId, embeddingId) => {
    const deleteOperationId = operationId();
    const result = await apiPost("/api/person-photo-delete", {
      embedding_id: embeddingId,
      operation_id: deleteOperationId,
    });
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    const removed = await loadDeletedFaces({ dedupe: false });
    await refreshPeopleProfile(personId);
    setPeopleGalleryImage(null);
    const canRestore = removed.deleted_faces?.some(face =>
      face.embedding_id === embeddingId && face.deleted_at === result.deleted_at &&
      face.person_id === result.person_id && face.person_lifecycle_status === "ACTIVE",
    );
    showToast(
      `Face moved to Removed faces for 30 days. ${result.retained_sightings || 0} linked sighting${result.retained_sightings === 1 ? "" : "s"} retained.`,
      "yellow",
      {
        title: "Face safely deleted",
        autoClose: 9000,
        action: canRestore ? {
          label: "Undo",
          run: guarded(() => restoreDeletedFace(embeddingId, personId, deleteOperationId)),
        } : undefined,
      },
    );
    return result;
  };

  const restoreDeletedFace = async (embeddingId, personId, undoDeleteOperationId) => {
    const result = await apiPost("/api/person-photo-restore", {
      embedding_id: embeddingId,
      operation_id: operationId(),
      ...(undoDeleteOperationId ? { undo_delete_operation_id: undoDeleteOperationId } : {}),
    });
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    await loadDeletedFaces({ dedupe: false });
    if (peopleGallery?.person?.effective_person_id === personId) await refreshPeopleProfile(personId);
    showToast("Face restored to the person’s photo library");
    return result;
  };

  const permanentlyDeleteFace = async (embeddingId) => {
    const result = await apiPost("/api/person-photo-purge", {
      embedding_id: embeddingId,
      operation_id: operationId(),
    });
    await invalidatePersonGraph(result);
    await loadPeople({ dedupe: false });
    await loadDeletedFaces({ dedupe: false });
    showToast(
      `${result.deleted_sightings || 0} linked sighting${result.deleted_sightings === 1 ? "" : "s"} removed from the live library. A safety backup was created first and keeps a recovery copy.`,
      "red",
      { title: "Live-library erasure complete", autoClose: 8000 },
    );
    return result;
  };

  const restorePeopleContext = async ({ person, history, image }, isCurrent) => {
    const generation = ++profileRequestRef.current;
    const stillCurrent = () => generation === profileRequestRef.current && isCurrent?.() !== false;
    const read = async (candidate, archived = false) => {
      try {
        return await loadPerson(candidate.person_id, archived, { silent: true });
      } catch (error) {
        if (isUnknownPerson(error, candidate.person_id)) return null;
        throw error;
      }
    };
    // Revalidate each destination before restoring editable data. Skip records that
    // are no longer accessible and keep transient errors retryable by the caller.
    let profile = null;
    let index = history.length;
    let skipped = false;
    try {
      for (let candidate = person; candidate; candidate = history[--index]?.person) {
        if (!stillCurrent()) return false;
        profile = await read(candidate);
        if (!profile && stillCurrent() && candidate.lifecycle_status === "ARCHIVED") {
          const historical = await read(candidate, true);
          if (historical?.person.lifecycle_status === "ARCHIVED") profile = historical;
        }
        if (profile) break;
        skipped = true;
      }
    } catch (error) {
      if (!stillCurrent()) return false;
      throw error;
    }
    if (!stillCurrent()) return false;
    const samePerson = index === history.length && person?.person_id === profile?.person.person_id;
    const existing = history.findIndex(item => item.person.person_id === profile?.person.person_id);
    setPeopleProfileHistory(profile ? history.slice(0, existing >= 0 ? Math.min(index, existing) : index) : []);
    setPeopleGallery(profile);
    setPeopleGalleryImage(samePerson ? image : null);
    if (skipped) showToast("This profile is no longer available here.", "yellow");
    return true;
  };

  const peopleBack = ({ clear = false } = {}) => {
    const previous = clear ? null : peopleProfileHistory.at(-1);
    return restorePeopleContext({
      person: previous?.person,
      history: previous ? peopleProfileHistory.slice(0, -1) : [],
      image: null,
    });
  };

  return {
    state: { peopleGallery, peopleGalleryImage, peopleProfileHistory, personGraph },
    actions: {
      referencePrepare: async (personId, file) => {
        const upload = await uploadFile(file);
        try {
          const result = await apiPost("/api/reference-prepare", { person_id: personId, path: upload.path });
          await refreshPeopleProfile(personId);
          return result;
        } catch (error) {
          await apiPost("/api/upload-file-discard", { path: upload.path }, { silent: true }).catch(() => {});
          throw error;
        }
      },
      referenceConfirm: async (personId, draft, state, acknowledged, commandId) => {
        const result = await apiPost("/api/reference-confirm", {person_id: personId, review_id: draft.review_id,
          recognition_state: state, no_context_acknowledged: acknowledged, operation_id: commandId});
        await loadPeople({ dedupe: false });
        await refreshPeopleProfile(personId);
        return result;
      },
      referenceCancel: async (personId, reviewId) => {
        await apiPost("/api/reference-cancel", {review_id: reviewId});
        await refreshPeopleProfile(personId);
      },
      referenceLifecycle: async (personId, referenceId, active, commandId) => {
        await apiPost("/api/reference-lifecycle", {person_id: personId, reference_id: referenceId, active, operation_id: commandId});
        await loadPeople({ dedupe: false });
        await refreshPeopleProfile(personId);
      },
      peopleOpen,
      refreshPeopleProfile,
      openPersonGraph,
      openPersonGraphNode,
      refreshPersonGraph,
      closePersonGraph,
      invalidatePersonGraph,
      createIdentifiedPerson,
      setPeopleGalleryImage,
      restorePeopleContext,
      peopleBack,
      savePeopleProfile,
      createManualAssociation: async (firstPersonId, secondPersonId, operationId) => {
        const result = await apiPost("/api/person-association", { first_person_id: firstPersonId, second_person_id: secondPersonId, operation_id: operationId });
        await invalidatePersonGraph(result);
        await loadPeople({ dedupe: false });
        await refreshPeopleProfile(firstPersonId);
        return result;
      },
      retireManualAssociation: async (personId, evidenceId, operationId) => {
        const result = await apiPost("/api/person-association-remove", { evidence_id: evidenceId, operation_id: operationId });
        await invalidatePersonGraph(result);
        await loadPeople({ dedupe: false });
        await refreshPeopleProfile(personId);
        return result;
      },
      savePersonNotes,
      setPeopleFavorite: setFavorite,
      copyPeopleId,
      setRepresentativePhoto,
      archivePerson,
      restorePerson,
      permanentlyDeletePerson,
      previewMergePeople,
      mergePeople,
      previewPersonPhotoMove,
      movePersonPhoto,
      deletePersonPhoto,
      restoreDeletedFace,
      permanentlyDeleteFace,
    },
  };
}
