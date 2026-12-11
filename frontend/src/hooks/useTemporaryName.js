import { useCallback, useEffect, useRef, useState } from "react";

import { useApiClient } from "./useApiClient.js";

const TEMPORARY_NAME = /^\s*somebody\s+0*\d{1,9}\s*$/i;

// Issue #122 B1: a blank Name, or an explicitly typed "Somebody N", asks for a temporary name.
export function isTemporaryNameRequest(value) {
  const text = String(value ?? "");
  return !text.trim() || TEMPORARY_NAME.test(text);
}

const newRequestId = () => (globalThis.crypto?.randomUUID?.() || `temporary-${Date.now()}-${Math.random().toString(16).slice(2)}`);

/**
 * Issue #122 B1: the Name field's "Somebody N" placeholder and its confirmation.
 *
 * The placeholder is a preview; nothing is allocated by opening or leaving a form. "Use temporary
 * name" reserves exactly the name shown. If another person took it first, the dialog shows the
 * new name and asks again. A confirmed reservation is reused for retries (the request ID can be
 * kept in a persisted draft so it also survives a reload).
 */
export function useTemporaryName({ enabled = true, requestId = "", onRequestId, confirmedName = "" } = {}) {
  const { apiGet, apiPost } = useApiClient();
  const [preview, setPreview] = useState(null);
  const [dialog, setDialog] = useState(null);
  const [busy, setBusy] = useState(false);
  const requestRef = useRef(requestId || "");
  const reservedRef = useRef(null);
  const pendingRef = useRef(null);
  useEffect(() => { if (requestId) requestRef.current = requestId; }, [requestId]);

  const refresh = useCallback(async () => {
    try {
      // A request that already reserved a name previews that name (for example after a reload).
      const query = requestRef.current ? `?request_id=${encodeURIComponent(requestRef.current)}` : "";
      const next = await apiGet(`/api/temporary-names/next${query}`, { silent: true, dedupe: false });
      if (next?.reserved) reservedRef.current = next;
      setPreview(next);
      return next;
    } catch {
      return null;
    }
  }, [apiGet]);
  useEffect(() => { if (enabled) refresh(); }, [enabled, refresh]);

  const finish = (value) => {
    const resolve = pendingRef.current;
    pendingRef.current = null;
    setDialog(null);
    resolve?.(value);
  };

  // Resolves to the name to save, or null when the operator chooses to edit the name instead.
  const resolveName = useCallback(async (value) => {
    if (!isTemporaryNameRequest(value)) return String(value).trim();
    // A staged draft that already holds a confirmed temporary name keeps it when the name is left
    // unchanged or blank; editing its other details never takes another number.
    const kept = String(confirmedName || "").trim();
    if (kept && TEMPORARY_NAME.test(kept) && (!String(value).trim() || String(value).trim().toLowerCase() === kept.toLowerCase())) return kept;
    const reserved = reservedRef.current;
    if (reserved && String(value).trim().toLowerCase() === reserved.name.toLowerCase()) return reserved.name;
    const shown = reserved?.name || (await refresh())?.name || preview?.name;
    if (!shown) throw new Error("A temporary name is not available right now. Enter a name, or try again.");
    return new Promise((resolve) => {
      pendingRef.current = resolve;
      setDialog({ name: shown, changed: false });
    });
  }, [confirmedName, preview, refresh]);

  const use = useCallback(async () => {
    if (!dialog) return;
    setBusy(true);
    try {
      if (!requestRef.current) {
        requestRef.current = newRequestId();
        onRequestId?.(requestRef.current);
      }
      const allocation = await apiPost("/api/temporary-names/reserve", {
        request_id: requestRef.current, expected_name: dialog.name,
      }, { silent: true });
      reservedRef.current = allocation;
      finish(allocation.name);
      refresh();
    } catch (error) {
      if (error?.code === "temporary_name_changed" && error.payload?.proposed?.name) {
        setDialog({ name: error.payload.proposed.name, changed: true });
        setPreview(error.payload.proposed);
      } else {
        throw error;
      }
    } finally {
      setBusy(false);
    }
  }, [apiPost, dialog, onRequestId, refresh]);

  // After the Person is saved, the next form needs a new request and a fresh preview.
  const reset = useCallback(() => {
    requestRef.current = "";
    reservedRef.current = null;
    refresh();
  }, [refresh]);

  return {
    reset,
    placeholder: reservedRef.current?.name || preview?.name || "",
    resolveName,
    dialogProps: {
      opened: Boolean(dialog), name: dialog?.name || "", changed: Boolean(dialog?.changed),
      busy, onUse: use, onEdit: () => { if (!busy) finish(null); },
    },
  };
}
