import { useCallback, useContext, useEffect, useLayoutEffect, useMemo, useState } from "react";
import nacl from "tweetnacl";
import { discardRestrictedCache, FormDraftContext, useRankCountry } from "./useProductProfile.js";
import { noteDraftChange } from "../draftCheckpoint.js";

const fieldNames = ["rank", "country"];
const empty = { data: null, boxes: {}, fields: {} };

// The installation holds the recipient's private key. Even the restricted shell
// can protect old plaintext drafts during migration without being able to open them.
function seal(publicKey, form, operation, field, value) {
  const recipient = Uint8Array.from(atob(publicKey), ch => ch.charCodeAt(0));
  const sender = nacl.box.keyPair();
  const nonce = nacl.randomBytes(nacl.box.nonceLength);
  const message = new TextEncoder().encode(JSON.stringify([form, operation, field, value]));
  const ciphertext = nacl.box(message, nonce, recipient, sender.secretKey);
  const bytes = new Uint8Array(sender.publicKey.length + nonce.length + ciphertext.length);
  bytes.set(sender.publicKey);
  bytes.set(nonce, sender.publicKey.length);
  bytes.set(ciphertext, sender.publicKey.length + nonce.length);
  return btoa(Array.from(bytes, byte => String.fromCharCode(byte)).join(""));
}

export function updateDraft(previous, next, form, publicKey, authorized) {
  if (!next) return empty;
  const data = discardRestrictedCache(next);
  data.identityOperationId ||= crypto.randomUUID();
  const same = previous.data?.identityOperationId === data.identityOperationId &&
    previous.data.action === data.action && previous.data.personId === data.personId &&
    previous.data.draftPersonKey === data.draftPersonKey;
  const boxes = { ...(same && previous.boxes) };
  const fields = authorized && same ? { ...previous.fields } : {};
  if (authorized) {
    for (const field of fieldNames) {
      if (typeof next[field] !== "string" || next[field] === fields[field]) continue;
      fields[field] = next[field];
      if (next[field]) boxes[field] = seal(publicKey, form, data.identityOperationId, field, next[field]);
      else delete boxes[field];
    }
  }
  return { data, boxes, fields };
}

export function readDraft(stored, form, publicKey, authorized) {
  if (!stored || typeof stored !== "object" || Array.isArray(stored)) return empty;
  if (stored.version === 1) return { data: discardRestrictedCache(stored.data), boxes: stored.boxes || {}, fields: {} };
  const migrated = updateDraft(empty, stored, form, publicKey, true);
  return authorized ? migrated : { ...migrated, fields: {} };
}

export function useFollowupDraft(form, canEdit, apiPost) {
  const publicKey = useContext(FormDraftContext);
  const rankCountry = useRankCountry();
  const authorized = rankCountry && canEdit;
  const key = `sentriface.${form}.followup`;
  const [draft, setDraft] = useState(() => {
    let saved;
    try { saved = JSON.parse(window.localStorage.getItem(key)); }
    catch { return empty; }
    return readDraft(saved, form, publicKey, authorized);
  });
  useLayoutEffect(() => {
    try {
      const saved = draft.data && { version: 1, data: draft.data, boxes: draft.boxes };
      window.localStorage.setItem(key, JSON.stringify(saved));
      noteDraftChange(key);
    } catch (error) { console.debug("[sentriface-ui] unable to save follow-up", key, error); }
  }, [key, draft]);

  // Open once per policy mount. Only merge a response into the exact ciphertext
  // that requested it, so typing, replacement or cancellation wins over a late read.
  const [initial] = useState(draft);
  useEffect(() => {
    if (!authorized || !Object.keys(initial.boxes).length) return;
    let current = true;
    apiPost("/api/form-draft/open", { form, operation: initial.data.identityOperationId, boxes: initial.boxes })
      .then(opened => {
        if (!current) return;
        setDraft(latest => {
          const fields = { ...latest.fields };
          for (const field of fieldNames) {
            if (opened[field] !== undefined && initial.boxes[field] === latest.boxes[field]) fields[field] = opened[field];
          }
          return { ...latest, fields };
        });
      }).catch(() => {}); // The API client reports failures. Keep the protected copy for reload.
    return () => { current = false; };
  }, [authorized, apiPost, form, initial]);

  const setValue = useCallback(change => setDraft(previous => {
    const visible = previous.data && { ...previous.data, ...(authorized && previous.fields) };
    const next = typeof change === "function" ? change(visible) : change;
    return updateDraft(previous, next, form, publicKey, authorized);
  }), [authorized, form, publicKey]);
  const value = useMemo(() => draft.data && { ...draft.data, ...(authorized && draft.fields) }, [draft, authorized]);
  return [value, setValue];
}
