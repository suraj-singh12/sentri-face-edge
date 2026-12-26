import { useEffect, useRef, useState } from "react";
import { Button, Center, Loader, Stack, Text } from "@mantine/core";
import { IconRestore } from "@tabler/icons-react";

import { BACKGROUND_REQUEST, useApiClient } from "../hooks/useApiClient.js";
import {
  DRAFT_KEYS, clearLocalDrafts, describeDrafts, hasUnfinishedWork, offerRestore, readLocalDrafts,
  reconcileOwner, registerDraftFlush, subscribeDraftChanges, writeLocalDrafts,
} from "../draftCheckpoint.js";
import { AdmissionGate, GateActions, GateNotice } from "./AdmissionGate.jsx";
import { formatBackupDateTime } from "../utils.js";

const CHECKPOINT_DELAY_MS = 1200;
const naturalList = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);

// Shown after sign-in, before the workspace reads its saved state (#238).
export function DraftRecoveryGate({ user, children }) {
  const { apiGet, apiPost } = useApiClient();
  const [phase, setPhase] = useState("checking");
  const [offer, setOffer] = useState(null);
  const [confirmDiscard, setConfirmDiscard] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const userId = user?.user_id;

  useEffect(() => {
    let cancelled = false;
    // AuthGate remounts this gate for every sign-in, so it always starts by checking.
    reconcileOwner(window.localStorage, userId);
    apiGet("/api/drafts", { silent: true, dedupe: false, background: true })
      .catch(() => null) // Unavailable checkpoints never block the workspace.
      .then((saved) => {
        if (cancelled) return;
        if (offerRestore(readLocalDrafts(window.localStorage), saved)) {
          setOffer(saved);
          setPhase("offer");
        } else setPhase("ready");
      });
    return () => { cancelled = true; };
  }, [apiGet, userId]);

  useDraftCheckpoints(phase === "ready", apiPost);

  if (phase === "checking") {
    return <Center mih="100vh"><Stack align="center"><Loader /><Text c="dimmed">Checking for unfinished work...</Text></Stack></Center>;
  }
  if (phase === "offer") {
    const restore = () => {
      writeLocalDrafts(window.localStorage, offer.entries);
      setPhase("ready");
    };
    const discard = async () => {
      setBusy(true);
      setError("");
      try {
        await apiPost("/api/drafts/discard", {}, { silent: true });
        clearLocalDrafts(window.localStorage);
        setPhase("ready");
      } catch (requestError) {
        setError(requestError?.message || "The unfinished work could not be discarded.");
      } finally {
        setBusy(false);
      }
    };
    const saved = offer.saved_at ? formatBackupDateTime(offer.saved_at) : "";
    return (
      <AdmissionGate
        icon={IconRestore}
        title="Restore unfinished work?"
        text={`SentriFace kept ${naturalList(describeDrafts(offer.entries))} for this account${saved ? ` (last changed ${saved})` : ""}.`}
      >
        <GateNotice tone="info" title="Nothing has been saved as evidence">
          Restoring reopens your draft exactly as you left it. Identities are confirmed only when you complete the review.
        </GateNotice>
        {error ? <GateNotice tone="crit" role="alert">{error}</GateNotice> : null}
        {confirmDiscard ? (
          <>
            <GateNotice tone="warn" role="alert">Discarding removes this unfinished work for good. Saved People and Events are not affected.</GateNotice>
            <GateActions>
              <Button variant="default" onClick={() => setConfirmDiscard(false)} disabled={busy}>Keep it</Button>
              <Button color="red" onClick={discard} loading={busy}>Discard unfinished work</Button>
            </GateActions>
          </>
        ) : (
          <GateActions>
            <Button variant="default" onClick={() => setConfirmDiscard(true)}>Discard…</Button>
            <Button onClick={restore} data-autofocus>Restore</Button>
          </GateActions>
        )}
      </AdmissionGate>
    );
  }
  return children;
}

// Keep the account's checkpoint current while the workspace is open.
function useDraftCheckpoints(enabled, apiPost) {
  const pending = useRef(new Set());
  // Last value sent per key, so re-renders that rewrite the same state send nothing.
  const sent = useRef(new Map());
  useEffect(() => {
    if (!enabled) return undefined;
    let timer = null;
    const take = () => {
      const keys = [...pending.current];
      pending.current.clear();
      if (!keys.length) return null;
      const local = readLocalDrafts(window.localStorage, keys);
      const changed = keys.filter((key) => sent.current.get(key) !== JSON.stringify(local[key] ?? null));
      if (!changed.length) return null;
      return Object.fromEntries(changed.map((key) => [key, local[key] ?? null]));
    };
    const flush = async () => {
      window.clearTimeout(timer);
      const entries = take();
      if (!entries) return;
      try {
        // A checkpoint follows state, not operator input, so it never extends the session (#237).
        await apiPost("/api/drafts", { entries }, { silent: true, background: true });
        for (const [key, value] of Object.entries(entries)) sent.current.set(key, JSON.stringify(value));
      } catch {
        for (const key of Object.keys(entries)) pending.current.add(key);
      }
    };
    // Keepalive lets the last checkpoint finish while the page unloads.
    const flushOnExit = () => {
      const entries = take();
      if (!entries) return;
      const token = document.querySelector('meta[name="sentriface-session-token"]')?.content || "";
      fetch("/api/drafts", {
        method: "POST",
        keepalive: true,
        headers: { "Content-Type": "application/json", "X-SentriFace-Session": token, ...BACKGROUND_REQUEST },
        body: JSON.stringify({ entries }),
      }).catch(() => {});
    };
    // Work already in this browser, including copies from before checkpoints existed.
    const existing = readLocalDrafts(window.localStorage);
    if (hasUnfinishedWork(existing)) for (const key of DRAFT_KEYS) if (key in existing) pending.current.add(key);
    const unsubscribe = subscribeDraftChanges((key) => {
      pending.current.add(key);
      window.clearTimeout(timer);
      timer = window.setTimeout(flush, CHECKPOINT_DELAY_MS);
    });
    const unregister = registerDraftFlush(flush);
    if (pending.current.size) timer = window.setTimeout(flush, CHECKPOINT_DELAY_MS);
    window.addEventListener("pagehide", flushOnExit);
    return () => {
      window.removeEventListener("pagehide", flushOnExit);
      unsubscribe();
      unregister();
      window.clearTimeout(timer);
      void flush();
    };
  }, [enabled, apiPost]);
}
