import { useCallback, useEffect, useRef, useState } from "react";

import {
  buildWorldEvidenceQuery,
  isInvalidWorldEvidenceError,
  requireWorldEvidenceContract,
} from "../utils/world.js";

function emptyEvidenceCollection() {
  return { data: null, loading: false, error: null, pageNumber: 1 };
}

export function emptyWorldEvidence(values = {}) {
  return {
    active: false,
    evidenceId: null,
    collection: "EVIDENCE",
    detail: null,
    binding: null,
    origin: null,
    notice: null,
    collections: {
      EVIDENCE: emptyEvidenceCollection(),
      MEDIA: emptyEvidenceCollection(),
    },
    ...values,
  };
}

export function useWorldEvidenceController({ apiGet, getEvent, getOrigin, onStale }) {
  const [evidence, setEvidence] = useState(() => emptyWorldEvidence());
  const evidenceRef = useRef(evidence);
  const requestsRef = useRef({
    EVIDENCE: { generation: 0, abort: null },
    MEDIA: { generation: 0, abort: null },
  });
  evidenceRef.current = evidence;

  const resetWorldEvidence = useCallback(({ notice = null } = {}) => {
    for (const request of Object.values(requestsRef.current)) request.abort?.abort();
    requestsRef.current = {
      EVIDENCE: { generation: requestsRef.current.EVIDENCE.generation + 1, abort: null },
      MEDIA: { generation: requestsRef.current.MEDIA.generation + 1, abort: null },
    };
    const next = emptyWorldEvidence({ notice });
    evidenceRef.current = next;
    setEvidence(next);
  }, []);

  const loadWorldEvidenceCollection = useCallback(async ({
    collection,
    cursor = null,
    cursors = [cursor],
    preserve = false,
  } = {}) => {
    const current = evidenceRef.current;
    const nextCollection = collection || current.collection || "EVIDENCE";
    if (!current.active || !current.evidenceId || !current.binding || !current.collections[nextCollection]) return null;
    const previousRequest = requestsRef.current[nextCollection];
    previousRequest.abort?.abort();
    const abort = new AbortController();
    const generation = previousRequest.generation + 1;
    requestsRef.current[nextCollection] = { generation, abort };
    setEvidence((value) => ({
      ...value,
      collection: nextCollection,
      collections: {
        ...value.collections,
        [nextCollection]: {
          ...value.collections[nextCollection],
          data: preserve ? value.collections[nextCollection].data : null,
          loading: true,
          error: null,
        },
      },
    }));
    try {
      const payload = requireWorldEvidenceContract(await apiGet(buildWorldEvidenceQuery({
        evidenceId: current.evidenceId,
        collection: nextCollection,
        filters: current.binding.filters,
        cursor,
        revision: current.binding.revision,
        asOf: current.binding.asOf,
      }), { dedupe: false, signal: abort.signal, silent: true, timeoutMs: 120_000 }), {
        evidenceId: current.evidenceId,
        collection: nextCollection,
        revision: current.binding.revision,
      });
      if (requestsRef.current[nextCollection].generation === generation) {
        setEvidence((value) => ({
          ...value,
          detail: payload.evidence[0],
          collections: {
            ...value.collections,
            [nextCollection]: { data: payload, loading: false, error: null, pageNumber: cursors.length, cursors },
          },
        }));
      }
      return payload;
    } catch (error) {
      if (error?.name === "AbortError") return null;
      if (requestsRef.current[nextCollection].generation !== generation) return null;
      if (isInvalidWorldEvidenceError(error)) {
        resetWorldEvidence({ notice: "World changed, so the previous evidence view was closed and the authoritative scope was reloaded." });
        return onStale?.();
      }
      setEvidence((value) => ({
        ...value,
        collections: {
          ...value.collections,
          [nextCollection]: { ...value.collections[nextCollection], loading: false, error },
        },
      }));
      throw error;
    }
  }, [apiGet, onStale, resetWorldEvidence]);

  const openWorldEvidence = useCallback((evidenceSummary, suppliedOrigin) => {
    const event = getEvent?.() || {};
    const origin = suppliedOrigin || getOrigin?.();
    if (!evidenceSummary?.evidence_id || (!origin?.binding && (!event?.active || !event.binding))) return null;
    for (const request of Object.values(requestsRef.current)) request.abort?.abort();
    const next = emptyWorldEvidence({
      active: true,
      evidenceId: evidenceSummary.evidence_id,
      binding: origin?.binding || event?.binding,
      origin: {
        level: "EVENT",
        eventId: event.eventId,
        collection: event.collection,
        pageNumber: event.collections?.[event.collection]?.pageNumber || 1,
      },
    });
    if (origin) next.origin = origin.origin;
    evidenceRef.current = next;
    setEvidence(next);
    return loadWorldEvidenceCollection({ collection: "EVIDENCE" });
  }, [getEvent, getOrigin, loadWorldEvidenceCollection]);

  const closeWorldEvidence = useCallback((expected = {}) => {
    const current = evidenceRef.current;
    if (
      (expected.evidenceId && current.evidenceId !== expected.evidenceId)
      || (expected.revision && current.binding?.revision !== expected.revision)
    ) return false;
    for (const request of Object.values(requestsRef.current)) request.abort?.abort();
    requestsRef.current = {
      EVIDENCE: { generation: requestsRef.current.EVIDENCE.generation + 1, abort: null },
      MEDIA: { generation: requestsRef.current.MEDIA.generation + 1, abort: null },
    };
    const next = { ...current, active: false, notice: null };
    evidenceRef.current = next;
    setEvidence(next);
    return true;
  }, []);

  const selectWorldEvidenceCollection = useCallback((collection) => {
    const current = evidenceRef.current;
    if (!current.active || !current.collections[collection]) return null;
    setEvidence((value) => ({ ...value, collection }));
    if (current.collections[collection].data) return current.collections[collection].data;
    return loadWorldEvidenceCollection({ collection });
  }, [loadWorldEvidenceCollection]);

  const nextWorldEvidencePage = useCallback((previous) => {
    const current = evidenceRef.current;
    const collection = current.collection;
    const state = current.collections[collection];
    const page = state?.data?.pagination?.[collection];
    const history = state?.cursors || [null];
    if (state?.loading || (previous ? history.length < 2 : !page?.has_more || !page.next_cursor)) return null;
    const cursors = previous ? history.slice(0, -1) : [...history, page.next_cursor];
    return loadWorldEvidenceCollection({ collection, cursor: cursors.at(-1), cursors, preserve: true });
  }, [loadWorldEvidenceCollection]);

  const refreshWorldEvidence = useCallback(() => loadWorldEvidenceCollection({
    collection: evidenceRef.current.collection,
    preserve: true,
  }), [loadWorldEvidenceCollection]);

  useEffect(() => () => {
    for (const request of Object.values(requestsRef.current)) request.abort?.abort();
  }, []);

  return {
    state: evidence,
    actions: {
      openWorldEvidence,
      closeWorldEvidence,
      selectWorldEvidenceCollection,
      nextWorldEvidencePage,
      refreshWorldEvidence,
      resetWorldEvidence,
      restoreWorldEvidence: setEvidence,
    },
  };
}
