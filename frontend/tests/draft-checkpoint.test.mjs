import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  DRAFT_KEYS, OWNER_KEY, WORK_KEYS, describeDrafts, flushDrafts, hasUnfinishedWork, noteDraftChange, offerRestore,
  readLocalDrafts, reconcileOwner, registerDraftFlush, subscribeDraftChanges, writeLocalDrafts,
} from "../src/draftCheckpoint.js";

const source = (path) => readFileSync(new URL(`../src/${path}`, import.meta.url), "utf8");

function storage(initial = {}) {
  const values = new Map(Object.entries(initial));
  return {
    getItem: (key) => (values.has(key) ? values.get(key) : null),
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: (key) => values.delete(key),
    dump: () => Object.fromEntries(values),
  };
}

const EVENT = JSON.stringify({ placeSeen: "Fictional hall" });

test("#238 another account's local working copy is removed before the workspace reads it", () => {
  const local = storage({ [OWNER_KEY]: "account-a", "sentriface.recognize.eventDraft": EVENT, "sentriface.peopleSort": '"seen"' });
  assert.equal(reconcileOwner(local, "account-b"), "switched");
  assert.equal(local.getItem("sentriface.recognize.eventDraft"), null);
  assert.equal(local.getItem("sentriface.peopleSort"), '"seen"'); // preferences are not drafts
  assert.equal(local.getItem(OWNER_KEY), "account-b");
  assert.equal(reconcileOwner(local, "account-b"), "same");
});

test("#238 copies from before checkpoints stay with the first account to sign in", () => {
  const legacy = storage({ "sentriface.recognize.eventDraft": EVENT });
  assert.equal(reconcileOwner(legacy, "account-a"), "claimed");
  assert.equal(legacy.getItem("sentriface.recognize.eventDraft"), EVENT);
  assert.equal(reconcileOwner(storage(), "account-a"), "fresh");
});

test("#238 restore is offered only when the account has saved work this window lacks", () => {
  const saved = { entries: { "sentriface.recognize.eventDraft": { placeSeen: "Fictional hall" } } };
  assert.equal(offerRestore({}, saved), true);
  assert.equal(offerRestore({ "sentriface.recognize.eventDraft": { placeSeen: "x" } }, saved), false);
  assert.equal(offerRestore({}, { entries: { "sentriface.activeView": "people" } }), false);
  assert.equal(offerRestore({}, null), false);
  assert.equal(hasUnfinishedWork({ "sentriface.queue.selectedFaces": [] }), false);
  // Found when #242's browser test met the restore gate: defaults are not unfinished work.
  const defaults = { "sentriface.activeView": "people", "sentriface.recognize.selectedFace": 1, "sentriface.queue.selectedGroupId": "g1",
    "sentriface.queue.selectedFaces": ["f1"], "sentriface.queue.accepted": true, "sentriface.recognize.followupDone": true,
    "sentriface.queue.completionIds": { a: "b" }, "sentriface.recognize.galleryImage": "x", "sentriface.reference.commands": {} };
  assert.equal(hasUnfinishedWork(defaults), false);
  assert.equal(offerRestore({}, { entries: defaults }), false);
  for (const key of WORK_KEYS) assert.ok(DRAFT_KEYS.includes(key), key);
  assert.deepEqual(describeDrafts(saved.entries), ["Event details"]);
});

test("#238 restored values round-trip through browser storage and only named keys are written", () => {
  const local = storage();
  writeLocalDrafts(local, { "sentriface.recognize.eventDraft": { placeSeen: "Fictional hall" }, "sentriface.other": 1, "sentriface.queue.accepted": null });
  assert.deepEqual(local.dump(), { "sentriface.recognize.eventDraft": EVENT });
  assert.deepEqual(readLocalDrafts(local), { "sentriface.recognize.eventDraft": { placeSeen: "Fictional hall" } });
});

test("#238 changes are announced for draft keys only and flushes run before lock", async () => {
  const seen = [];
  const stop = subscribeDraftChanges((key) => seen.push(key));
  noteDraftChange("sentriface.recognize.eventDraft");
  noteDraftChange("sentriface.peopleSort");
  stop();
  assert.deepEqual(seen, ["sentriface.recognize.eventDraft"]);
  let flushed = 0;
  const unregister = registerDraftFlush(async () => { flushed += 1; throw new Error("offline"); });
  await flushDrafts();
  unregister();
  assert.equal(flushed, 1);
  assert.ok(DRAFT_KEYS.includes("sentriface.reference.commands"));
});

test("#238 lock and sign-out checkpoint first and the desktop lock request uses the same path", () => {
  const gate = source("components/AuthGate.jsx");
  assert.match(gate, /const logout = async \(\) => \{\s+await flushDrafts\(\);/);
  assert.match(gate, /const lock = async \(\) => \{\s+await flushDrafts\(\);/);
  assert.match(gate, /sentriface-desktop-lock/);
  // Found by the real-time idle trial: a checkpoint after sign-in counted as operator activity.
  assert.match(source("components/DraftRecoveryGate.jsx"), /apiPost\("\/api\/drafts", \{ entries \}, \{ silent: true, background: true \}\)/);
  assert.match(source("SentriFaceApp.jsx"), /<DraftRecoveryGate user=\{auth\.user\}>/);
  assert.match(source("hooks/usePersistentState.js"), /noteDraftChange\(key\)/);
  assert.match(source("hooks/useFollowupDraft.js"), /noteDraftChange\(key\)/);
});

test("#237 timers and status checks declare themselves automatic", () => {
  assert.match(source("hooks/useApiClient.js"), /"X-SentriFace-Activity": "background"/);
  assert.match(source("SentriFaceApp.jsx"), /loadBackups\(\{ silent: true, background: true \}\)/);
  assert.match(source("hooks/useQueueController.js"), /queue-progress\?job_id=\$\{encodeURIComponent\(jobId\)\}`, \{ background: true \}/);
  assert.match(source("components/AuthGate.jsx"), /action: "heartbeat" \}, \{ silent: true, background: true \}/);
  // Found in the #240 review: focus-triggered licence refreshes counted as activity.
  assert.match(source("hooks/useLicenseController.js"), /apiGet\("\/api\/license\/status", \{ silent: true, dedupe: false, background: true \}\)/);
});

test("#239 desktop media URLs carry no page token", () => {
  assert.match(source("utils.js"), /sentriface-shell"\]'\)\?\.content === "desktop"\) \{\s+return `\/media\?path=\$\{encodeURIComponent\(path\)\}`;/);
});
