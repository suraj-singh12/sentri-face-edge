import { useCallback, useEffect, useRef, useState } from "react";

import { invalidateApiReads, useApiClient } from "./useApiClient.js";

export function useLicenseController() {
  const { apiGet, apiPost, showToast } = useApiClient();
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activating, setActivating] = useState(false);
  const [error, setError] = useState("");
  const [justActivated, setJustActivated] = useState(false);
  const generation = useRef(0);
  const lastPolicy = useRef("");

  const applyStatus = useCallback(next => {
    const policy = [next?.enforced, next?.licensed, next?.rank_country].join("/");
    if (lastPolicy.current !== policy) invalidateApiReads();
    lastPolicy.current = policy;
    setStatus(next);
  }, []);

  const refresh = useCallback(async () => {
    const request = ++generation.current;
    try {
      // Focus and expiry refreshes are status checks, not operator activity (#237).
      const next = await apiGet("/api/license/status", { silent: true, dedupe: false, background: true });
      if (request === generation.current) {
        applyStatus(next);
        setError("");
      }
    } catch (caught) {
      if (request === generation.current) {
        setError(caught?.message || "License status is unavailable");
      }
    } finally {
      if (request === generation.current) setLoading(false);
    }
  }, [apiGet, applyStatus]);

  useEffect(() => {
    refresh();
    const restrict = () => { applyStatus(null); refresh(); };
    window.addEventListener("focus", refresh);
    window.addEventListener("sentriface-license-required", restrict);
    return () => {
      window.removeEventListener("focus", refresh);
      window.removeEventListener("sentriface-license-required", restrict);
    };
  }, [refresh, applyStatus]);

  const expires = status?.license?.expires_at;
  useEffect(() => {
    if (!expires) return;
    const deadline = Date.parse(expires);
    let timer;
    function schedule() {
      const remaining = deadline - Date.now();
      timer = window.setTimeout(() => {
        if (Date.now() < deadline) schedule();
        else {
          applyStatus(null);
          refresh();
        }
      }, Math.min(2_147_000_000, Math.max(0, remaining)));
    }
    schedule();
    return () => window.clearTimeout(timer);
  }, [expires, applyStatus, refresh]);

  const activate = useCallback(async (token) => {
    setActivating(true);
    setError("");
    try {
      const next = await apiPost("/api/license/activate", { token }, { silent: true });
      ++generation.current;
      applyStatus(next);
      setJustActivated(Boolean(next?.licensed));
      setLoading(false);
      showToast("SentriFace Edge is activated", "teal");
      return next;
    } catch (caught) {
      const message = caught?.message || "The license was refused";
      // Read the slot again in case the save committed before the reply was lost.
      await refresh();
      setError(message);
      throw caught;
    } finally {
      setActivating(false);
    }
  }, [apiPost, applyStatus, refresh, showToast]);

  return { status, loading, activating, error, justActivated, refresh, activate };
}
