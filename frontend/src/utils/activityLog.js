// Plain-language summaries for the Activity log (r4 settings.js panes.activity).
import { hasRecognitionDetails, recognitionGuidance } from "./recognitionCopy.js";

const TITLES = {
  startup: "SentriFace started",
  "shutdown-requested": "SentriFace is stopping",
  "initial-admin-created": "Owner account created",
  login: "Signed in",
  logout: "Signed out",
  "window-claimed": "Moved to this window",
  "password-changed": "Password changed",
  "required-password-set": "Chose a new password",
  "account-created": "Created an account",
  "account-updated": "Changed an account",
  "account-password-reset": "Reset a password",
  "authorization-denied": "Access refused",
  "disaster-recovery-risk-acknowledged": "Safety copy skipped",
  "disaster-recovery-configured": "Safety copy set up",
  "automatic-recovery-backup": "Safety copy made",
  "automatic-recovery-backup-failed": "Safety copy could not be made",
  "backup-created": "Backup created",
  "backup-deleted": "Backup deleted",
  "backup-imported": "Backup imported",
  "backup-exported": "Backup exported",
  "backup-restored": "Restored from a backup",
  "backup-restore-interrupted-recovered": "Interrupted restore recovered",
  "person-created": "Added a person",
  "person-archive": "Archived a person",
  "person-restore": "Restored a person",
  "person-merged": "Merged two people",
  "person-purge": "Erased a person",
  "person-notes-update": "Updated notes",
  "person-preferences": "Changed profile preferences",
  "person-photo-move": "Moved a photo",
  "person-photo-delete": "Removed a face",
  "person-photo-restore": "Restored a face",
  "person-photo-purge": "Erased a face",
  "observation-identity-corrected": "Corrected an Event",
  "photo-review-completed": "Finished a review",
  "queue-encounter-completed": "Finished a review",
  "queue-confirm-existing": "Confirmed a person",
  "queue-confirm-new": "Added a person from a review",
  "queue-reject-match": "Rejected a suggestion",
  "queue-skip": "Left a face for later",
  "queue-discard": "Discarded a face",
  "queue-session-discard": "Discarded a batch",
  "queue-refresh-suggestions": "Refreshed suggestions",
  "queue-resume-skipped": "Resumed skipped faces",
  "queue-scan": "Prepared photos for review",
  "reject-pending": "Rejected a pending face",
  recognize: "Checked a photo",
  "recognize-batch": "Checked photos",
  upload: "Added a photo",
  "upload-batch": "Added photos",
  "input-rejected": "Skipped unusable files",
  "model-setup-required": "Face recognition needs setup",
  "model-file-selected": "Recognition file chosen",
  "model-bundle-prepared": "Recognition files prepared",
  "model-setup-refused": "Recognition setup stopped",
  "models-activated": "Recognition files activated",
  "model-runtime-operation": "Recognition file change",
  "library-model-lineage-bound": "Original files verified",
  "deleted-face-retention": "Cleaned up removed faces",
  "deleted-face-retention-failed": "Removed-face cleanup failed",
  "startup-scavenge-failed": "Startup cleanup failed",
  "bundled-research-model-provisioning-failed": "Recognition setup failed",
  error: "Something went wrong",
};

const LEVELS = {
  "authorization-denied": "warning",
  "disaster-recovery-risk-acknowledged": "warning",
  "input-rejected": "warning",
  "model-setup-required": "warning",
  "model-setup-refused": "error",
  "backup-restore-interrupted-recovered": "warning",
  "person-archive": "warning",
  "person-purge": "warning",
  "person-photo-purge": "warning",
  "automatic-recovery-backup-failed": "error",
  "deleted-face-retention-failed": "error",
  "startup-scavenge-failed": "error",
  "bundled-research-model-provisioning-failed": "error",
  error: "error",
  "backup-created": "success",
  "automatic-recovery-backup": "success",
  "disaster-recovery-configured": "success",
  "photo-review-completed": "success",
  "queue-encounter-completed": "success",
  "person-created": "success",
  "person-merged": "success",
  "account-created": "success",
};

export const LEVEL_LABELS = { info: "Info", success: "Success", warning: "Warning", error: "Error" };

// Use the same projection for the table, detail dialog, search and JSONL.
export function displayActivity(record) {
  const name = String(record.event || record.type || "event");
  const recognition = hasRecognitionDetails(name) || name.startsWith("models-")
    || String(record.endpoint || "").startsWith("/api/models/");
  if (recognition) {
    const event = supportEventName(name);
    let message;
    if (name === "model-setup-refused") message = recognitionGuidance(record.code);
    if (name === "model-file-selected") {
      const roles = { detector: "Face finder file", recognizer: "Face matching file", calibration: "Matching settings" };
      if (Object.hasOwn(roles, record.kind)) message = roles[record.kind];
    }
    if (name === "model-runtime-operation") {
      message = record.status === "COMMITTED" ? "Change completed" : "Check the current files in System details.";
    }
    return { event, timestamp: record.timestamp, actor: record.actor, level: activityLevel(record), message };
  }
  const { runtime, ...display } = record;
  if (name === "startup" && runtime === "dev") display.message = "Demo mode";
  for (const [key, value] of Object.entries(display)) {
    if (["actor", "username", "occasion", "notes", "filename"].includes(key)) continue;
    if (hasRecognitionDetails(key) || hasRecognitionDetails(JSON.stringify(value))) delete display[key];
  }
  if (name === "error") {
    delete display.error;
    display.message = "The request failed. Copy the reference if you need support.";
  }
  if (name === "input-rejected") delete display.message;
  return display;
}

export function supportEventName(name) {
  return Object.hasOwn(TITLES, name) ? TITLES[name] : "Other activity";
}

export function activityTitle(name) {
  const key = String(name || "event");
  if (TITLES[key]) return TITLES[key];
  const words = key.replace(/[_-]+/g, " ").trim();
  return words ? words[0].toUpperCase() + words.slice(1) : "Activity";
}

export function activityLevel(event) {
  if (event?.level && LEVEL_LABELS[event.level]) return event.level;
  const name = String(event?.event || "");
  if (LEVELS[name]) return LEVELS[name];
  if (/fail|error/.test(name)) return "error";
  if (name.includes("warn")) return "warning";
  if (name === "recognize" && Number(event?.faces || 0) > 0) return "success";
  return "info";
}

export function activityActor(event) {
  const who = event?.actor || event?.username || event?.user || event?.by;
  return who ? String(who) : "System";
}

const plural = (count, word) => `${count} ${word}${Number(count) === 1 ? "" : "s"}`;

function formatSize(value) {
  const bytes = Number(value || 0);
  if (!bytes) return "";
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  if (bytes < 1024 ** 3) return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
  return `${(bytes / 1024 ** 3).toFixed(1)} GB`;
}

export function activityDetails(event, describeBackupReason = () => "") {
  if (!event) return "";
  const name = String(event.event || "");
  if (event.message) return String(event.message);
  if (event.error) return String(event.error);
  if (name === "startup") return "";
  if (name === "account-created" || name === "account-updated") {
    const roles = Array.isArray(event.roles) ? event.roles.map(role => role[0].toUpperCase() + role.slice(1)).join(", ") : "";
    return [event.target_username || event.account || "", roles].filter(Boolean).join(" · ");
  }
  if (name === "account-password-reset") return event.target_username ? `For ${event.target_username}` : "";
  if (name.startsWith("backup-") || name === "automatic-recovery-backup") {
    const parts = [describeBackupReason(event), formatSize(event.size_bytes)];
    if (event.complete === false || Number(event.missing_file_count || 0) > 0) parts.push(`${plural(event.missing_file_count || 0, "file")} missing`);
    return parts.filter(Boolean).join(" · ");
  }
  if (name === "recognize") return plural(event.faces ?? 0, "face") + " found";
  if (name === "recognize-batch") return [event.photos != null ? plural(event.photos, "photo") : "", event.faces != null ? plural(event.faces, "face") : ""].filter(Boolean).join(" · ");
  if (name === "upload") return [event.filename || "", formatSize(event.stored_size)].filter(Boolean).join(" · ");
  if (name === "upload-batch") return plural(event.files ?? 0, "file");
  if (name === "input-rejected") return `${plural(event.rejected_count || 0, "file")} could not be used`;
  if (name === "queue-scan") return event.groups != null ? plural(event.groups, "group") : "";
  if (name === "photo-review-completed" || name === "queue-encounter-completed") {
    return [event.occasion || "", event.faces != null ? plural(event.faces, "face") : ""].filter(Boolean).join(" · ");
  }
  if (name === "login" && event.reason) return String(event.reason).replace(/[_-]+/g, " ");
  // Entries without a plain-language summary show their short sanitized values, so rows stay distinguishable.
  if (!TITLES[name]) return genericDetails(event);
  return "";
}

const GENERIC_SKIP = new Set(["event", "timestamp", "level", "actor", "username", "user", "by", "message", "error"]);

function genericDetails(event) {
  return Object.entries(event)
    .filter(([key, value]) => !GENERIC_SKIP.has(key) && ["string", "number", "boolean"].includes(typeof value) && String(value).length <= 60)
    .slice(0, 3)
    .map(([key, value]) => `${key.replace(/[_-]+/g, " ").replace(/^./, letter => letter.toUpperCase())} ${value}`)
    .join(" · ");
}

export function activitySearchText(entry) {
  return [entry.title, entry.who, entry.details, LEVEL_LABELS[entry.level], entry.event].filter(Boolean).join(" ").toLowerCase();
}
