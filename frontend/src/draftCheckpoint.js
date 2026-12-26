// Unfinished work is checkpointed to the signed-in account's encrypted library (#238).
// Browser storage remains the live working copy. The server copy survives a restart,
// a new desktop session or a different browser profile, and belongs to one account.
// Keep this list equal to sentriface/operator_drafts.py::DRAFT_KEYS.
export const DRAFT_KEYS = [
  "sentriface.activeView",
  "sentriface.recognize.result",
  "sentriface.recognize.selectedFace",
  "sentriface.recognize.gallery",
  "sentriface.recognize.galleryImage",
  "sentriface.recognize.followup",
  "sentriface.recognize.followupDone",
  "sentriface.recognize.targetPerson",
  "sentriface.recognize.eventDraft",
  "sentriface.queue.completionIds",
  "sentriface.queue.sessionId",
  "sentriface.queue.event",
  "sentriface.queue.eventDraft",
  "sentriface.queue.regroupedDrafts",
  "sentriface.queue.selectedGroupId",
  "sentriface.queue.selectedFaces",
  "sentriface.queue.accepted",
  "sentriface.queue.followup",
  "sentriface.queue.followupDone",
  "sentriface.reference.commands",
];
const DRAFT_SET = new Set(DRAFT_KEYS);
export const OWNER_KEY = "sentriface.draftOwner";
// Keys whose presence means real unfinished work. Navigation and selection state such as
// the active view or the selected face (default 1) is restored with it but never prompts.
export const WORK_KEYS = [
  "sentriface.recognize.result",
  "sentriface.recognize.targetPerson",
  "sentriface.recognize.followup",
  "sentriface.recognize.eventDraft",
  "sentriface.queue.sessionId",
  "sentriface.queue.event",
  "sentriface.queue.eventDraft",
  "sentriface.queue.regroupedDrafts",
  "sentriface.queue.followup",
  "sentriface.reference.commands",
];
const listeners = new Set();
const flushers = new Set();

export const isDraftKey = (key) => DRAFT_SET.has(key);

export function noteDraftChange(key) {
  if (!DRAFT_SET.has(key)) return;
  for (const listener of listeners) listener(key);
}

export function subscribeDraftChanges(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function registerDraftFlush(flush) {
  flushers.add(flush);
  return () => flushers.delete(flush);
}

// Called before lock or sign-out so the checkpoint is current before the session ends.
export async function flushDrafts() {
  await Promise.all([...flushers].map((flush) => Promise.resolve(flush()).catch(() => {})));
}

function meaningful(value) {
  if (value === null || value === undefined || value === false || value === "") return false;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

export function readLocalDrafts(storage, keys = DRAFT_KEYS) {
  const entries = {};
  for (const key of keys) {
    try {
      const raw = storage.getItem(key);
      if (raw !== null) entries[key] = JSON.parse(raw);
    } catch { /* An unreadable local value is not checkpointed. */ }
  }
  return entries;
}

export function hasUnfinishedWork(entries) {
  return WORK_KEYS.some((key) => meaningful(entries?.[key]));
}

export function writeLocalDrafts(storage, entries) {
  for (const [key, value] of Object.entries(entries || {})) {
    if (DRAFT_SET.has(key) && value !== null && value !== undefined) storage.setItem(key, JSON.stringify(value));
  }
}

export function clearLocalDrafts(storage) {
  for (const key of DRAFT_KEYS) storage.removeItem(key);
}

// Decide who owns the local working copy before the workspace reads it.
// Local copies made before this release have no owner. The first account to sign in
// keeps them, which is what that browser showed before. Another account's copy is
// removed locally because its owner's checkpoint keeps it on the server.
export function reconcileOwner(storage, userId) {
  const owner = storage.getItem(OWNER_KEY);
  if (owner === userId) return "same";
  const local = hasUnfinishedWork(readLocalDrafts(storage));
  if (owner) clearLocalDrafts(storage);
  storage.setItem(OWNER_KEY, userId);
  if (owner) return "switched";
  return local ? "claimed" : "fresh";
}

export function offerRestore(local, saved) {
  return hasUnfinishedWork(saved?.entries) && !hasUnfinishedWork(local);
}

export function describeDrafts(entries) {
  const parts = [];
  if (meaningful(entries?.["sentriface.recognize.result"])) parts.push("a Check a photo review");
  if (meaningful(entries?.["sentriface.recognize.eventDraft"]) || meaningful(entries?.["sentriface.queue.eventDraft"])) parts.push("Event details");
  if (meaningful(entries?.["sentriface.queue.sessionId"]) || meaningful(entries?.["sentriface.queue.event"])) parts.push("a Review photos session");
  if (meaningful(entries?.["sentriface.recognize.followup"]) || meaningful(entries?.["sentriface.queue.followup"])) parts.push("person details");
  if (meaningful(entries?.["sentriface.reference.commands"])) parts.push("reference photo changes");
  return parts.length ? parts : ["unfinished work"];
}
