// Hints come only from the File supplied by the browser. Managed media paths and
// Event dates have separate meanings and must never be used as fallbacks.
export function fileModifiedDay(file) {
  if (!Number.isFinite(file?.lastModified)) return null;
  const date = new Date(file.lastModified);
  if (!Number.isFinite(date.getTime())) return null;
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, "0"), String(date.getDate()).padStart(2, "0")].join("-");
}

export function fileDateHint(days) {
  const known = [...new Set(days.filter(Boolean))].sort();
  if (!known.length) return "File modification date unavailable.";
  const missing = days.some(day => !day) ? " Some file dates are unavailable." : "";
  const dates = known.length === 1 ? `File modified on ${known[0]}.` : `Different file modification dates (${known[0]} to ${known.at(-1)}).`;
  return dates + missing + " The capture date is unverified.";
}
