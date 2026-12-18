export function mediaUrl(path) {
  const session = globalThis.document?.querySelector('meta[name="sentriface-session-token"]')?.content || "";
  return `/media?path=${encodeURIComponent(path)}&session=${encodeURIComponent(session)}`;
}

export function imageIdFromPath(path) {
  const parts = String(path || "").split(/[\\/]/).filter(Boolean);
  return parts.at(-1) || "unknown-image";
}

export function currentDateTimeParts() {
  const now = new Date();
  const date = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
  const time = [
    String(now.getHours()).padStart(2, "0"),
    String(now.getMinutes()).padStart(2, "0"),
  ].join(":");
  return { date, time };
}

export function recognitionText(match) {
  if (!match || !match.is_known) return "New Person";
  return `${match.name} · ${matchDisplay(match).badge}`;
}

export function isNewPersonSuggestion(match) {
  return !match || !match.is_known;
}

// Issue #122 A7: r4 similarity bands (identify.js BAND). The calibrated tiers map onto r4's four
// bands: strong 4, likely 3, possible 2, anything below the suggestion threshold 1. The words
// describe likeness only, never confidence or probability.
export const SIMILARITY_BANDS = { 4: "Strong similarity", 3: "Moderate similarity", 2: "Weak similarity", 1: "Very weak similarity" };
const SIMILARITY_GUIDANCE = {
  4: "The faces are very alike. Compare them yourself before confirming",
  3: "The faces are fairly alike. Check carefully — this is often a different person",
  2: "Only a slight likeness. Probably someone else",
  1: "Only a slight likeness. Probably someone else",
};
const SIMILARITY_COLORS = { 4: "green", 3: "green", 2: "yellow", 1: "gray" };

export function similarityBand(match) {
  switch (match?.classification) {
    case "duplicate":
    case "strong": return 4;
    case "likely": return 3;
    case "possible": return 2;
    default: return 1;
  }
}

export function matchDisplay(match) {
  if (match?.classification === "draft") return { band: null, badge: "Event draft", color: "teal", guidance: "Proposed from a resolved face in this Event" };
  if (match?.classification === "manual") return { band: null, badge: "Chosen by hand", color: "teal", guidance: "No similarity is shown for a person you chose yourself" };
  const band = similarityBand(match);
  return { band, badge: SIMILARITY_BANDS[band], color: SIMILARITY_COLORS[band], guidance: SIMILARITY_GUIDANCE[band] };
}
// Browse People may show the returned cosine score as a percentage of its scale.
export function formatSimilarityPercent(match) {
  if (["manual", "draft"].includes(match?.classification) || !Number.isFinite(match?.score)) return null;
  // Clamp only numerical noise at the ends of the cosine range.
  if (Math.abs(match.score) > 1.000001) return null;
  const rounded = Math.round(Math.max(-1, Math.min(1, match.score)) * 1000) / 10;
  return `${rounded.toFixed(1)}%`;
}

export function qualityColor(status) {
  return { good: "green", ambiguous: "yellow", unknown: "gray", bad: "red", warn: "yellow" }[status] || "gray";
}

export function profileLine(profile) {
  if (!profile) return "Starting...";
  if (profile.runtime === "dev") return "Demo mode · Test results only";
  return `Ready on this computer · ${titleCase(profile.hardware_tier)} performance`;
}

export function tabLabel(view) {
  return {
    recognize: "Check a photo",
    queue: "Review photos",
    people: "People",
    encounters: "Events",
    world: "World",
    debug: "Settings",
  }[view];
}

const STORED_DATE = /^(\d{4}-\d{2}-\d{2})(?:$|T(?!.*(?:Z|[+-]\d{2}:?\d{2})$))/;

const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// r4 fmtDate: "22 Nov 2026". A stored date-only value is read as text, never through a clock.
export function displayDate(year, month, day) {
  return `${Number(day)} ${SHORT_MONTHS[Number(month) - 1]} ${year}`;
}

// Genuine system timestamps (backups, sign-ins, activity) in the r4 date style.
export function formatSystemDate(value) {
  const parsed = new Date(value);
  if (!value || Number.isNaN(parsed.getTime())) return String(value || "-");
  return displayDate(parsed.getFullYear(), parsed.getMonth() + 1, parsed.getDate());
}

export function formatSystemTime(value) {
  const parsed = new Date(value);
  if (!value || Number.isNaN(parsed.getTime())) return "";
  return `${String(parsed.getHours()).padStart(2, "0")}:${String(parsed.getMinutes()).padStart(2, "0")}`;
}

function recordedDate(value) {
  const text = String(value || "").trim();
  if (!text) return null;
  const stored = STORED_DATE.exec(text);
  if (stored) {
    const [year, month, day] = stored[1].split("-");
    return displayDate(year, month, day);
  }
  const parsed = new Date(text);
  if (Number.isNaN(parsed.getTime())) return null;
  return displayDate(parsed.getFullYear(), parsed.getMonth() + 1, parsed.getDate());
}

// The one formatter for when an Event happened. It shows only what was recorded.
export function formatEventWhen(time) {
  const date = recordedDate(time?.date);
  if (!date) return "Date unknown";
  const start = time.time_precision === "unknown" ? "" : time.start_time || "";
  if (!start) return `${date} · Time unknown`;
  if (time.time_precision === "approximate") return `${date} · About ${start}`;
  return `${date} · ${start}${time.end_time ? `–${time.end_time}` : ""}`;
}

export function formatEventDate(value) {
  return recordedDate(value) || "Date unknown";
}

export function formatSavedTime(value) {
  if (!value) return "—";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? String(value) : parsed.toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

export function formatOccurrence(item) {
  return item?.event_time ? formatEventWhen(item.event_time) : formatSavedTime(item?.occurred_at);
}

export function formatSeenDateTime(detail) {
  return formatEventWhen({
    date: detail.date,
    time_precision: detail.time_precision || (detail.time ? "exact" : "unknown"),
    start_time: detail.time,
    end_time: detail.end_time,
  });
}

export function plural(count, noun) {
  return `${count} ${noun}${count === 1 ? "" : "s"}`;
}

export function galleryImages(payload) {
  return payload.embeddings.map((record) => record.crop_path || record.source_image).filter(Boolean);
}

export function detailsForEmbedding(details, embeddingId) {
  return (details || []).filter((detail) => detail.embedding_id === embeddingId);
}

export function personProfile(payload, imageSelected = false) {
  const person = requirePersonContract(payload.person);
  const metadata = payload.person.metadata || {};
  return {
    personId: person.person_id,
    rank: metadata.rank || "",
    name: person.name,
    country: metadata.country || "",
    importance: metadata.importance || "Regular",
    tags: Array.isArray(person.tags) ? person.tags : Array.isArray(metadata.tags) ? metadata.tags : [],
    createdAt: person.created_at || "",
    addedBy: metadata.added_by || "",
    scopeLabel: imageSelected ? "Person summary · selected face shown" : "Person summary",
  };
}

export function requirePersonContract(person) {
  if (!person || !person.person_id || !person.name) throw new Error("Invalid person read contract");
  if (!["ACTIVE", "ARCHIVED", "DELETED", "MERGED"].includes(person.lifecycle_status)) {
    throw new Error(`Invalid person lifecycle contract for ${person.person_id}`);
  }
  if (!("canonical_person_id" in person) || !person.effective_person_id || !Array.isArray(person.allowed_actions)) {
    throw new Error(`Incomplete person identity contract for ${person.person_id}`);
  }
  return person;
}

export function personAllows(person, action) {
  return requirePersonContract(person).allowed_actions.includes(action);
}

export async function droppedImageFiles(dataTransfer) {
  const items = Array.from(dataTransfer?.items || []);
  if (items.length && items[0].webkitGetAsEntry) {
    const files = [];
    await Promise.all(items.map(async (item) => {
      const entry = item.webkitGetAsEntry();
      if (entry) await collectEntryFiles(entry, files);
    }));
    return files;
  }
  return Array.from(dataTransfer?.files || []);
}

export function uploadRelativePath(file) {
  return file.webkitRelativePath || file.droppedRelativePath || file.name;
}

export function clearFile(ref) {
  if (ref.current) ref.current.value = "";
}

async function collectEntryFiles(entry, files) {
  if (entry.isFile) {
    const file = await entryFile(entry);
    const relativePath = String(entry.fullPath || "").replace(/^\/+/, "");
    if (relativePath && !file.webkitRelativePath) Object.defineProperty(file, "droppedRelativePath", { value: relativePath });
    files.push(file);
    return;
  }
  if (!entry.isDirectory) return;
  const reader = entry.createReader();
  let batch = await readEntries(reader);
  while (batch.length) {
    await Promise.all(batch.map((item) => collectEntryFiles(item, files)));
    batch = await readEntries(reader);
  }
}

function titleCase(value) {
  return String(value || "")
    .split(/[\s_-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function entryFile(entry) {
  return new Promise((resolve, reject) => entry.file(resolve, reject));
}

function readEntries(reader) {
  return new Promise((resolve, reject) => reader.readEntries(resolve, reject));
}

const EVENT_CONTEXT_LABELS = { ordinary: "Ordinary / small", public: "Public / group", unknown: "Unknown" };

export function eventContextLabel(context) {
  return EVENT_CONTEXT_LABELS[context] || "Unknown";
}


export function noteMentionIdsForContent(content, mentionIds) {
  if (!String(content || "").trim()) return [];
  return [...new Set((mentionIds || []).map(String).filter(Boolean))];
}

export function requiredFieldErrors(values, fields) {
  const errors = {};
  for (const [key, label] of fields) {
    const value = values?.[key];
    if (value === null || value === undefined || !String(value).trim()) errors[key] = `${label} is required`;
  }
  return errors;
}

export function backupReminderDue(lastDataChange, backups = []) {
  const changed = Date.parse(lastDataChange || "");
  if (Number.isNaN(changed)) return false;
  const usable = backups.filter((backup) => backup.complete !== false && backup.restorable !== false);
  const latest = Math.max(...usable.map((backup) => Date.parse(backup.created_at || "")).filter((value) => !Number.isNaN(value)), -Infinity);
  return changed > latest;
}

const BACKUP_REASON_LABELS = [
  ["before-person-delete-", "Safety copy before deleting a person"],
  ["before-person-archive-", "Safety copy before archiving a person"],
  ["before-face-permanent-delete-", "Safety copy before erasing a face"],
  ["before-face-delete-", "Safety copy before removing a face"],
  ["before-expired-face-purge-", "Safety copy before 30-day face cleanup"],
  ["before-restore-", "Safety copy before restoring a backup"],
  ["before-schema-migration-", "Safety copy before upgrading SentriFace data"],
  ["automatic-recovery", "First recovery backup"],
];

export function backupLabel(backup) {
  const reason = String(backup?.reason || "");
  if (!reason) return backup?.imported_from_backup_id ? "Imported backup" : "Manual backup";
  const match = BACKUP_REASON_LABELS.find(([prefix]) => reason.startsWith(prefix));
  return match ? match[1] : "Backup";
}

export function formatBackupDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value || "-");
  return `${formatSystemDate(value)} at ${formatSystemTime(value)}`;
}
