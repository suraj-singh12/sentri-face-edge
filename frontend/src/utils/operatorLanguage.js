export const EVIDENCE_LABELS = {
  CO_OBSERVED: "Seen together",
  NOTE_REFERENCE: "Mentioned in a note",
  MANUAL_ASSOCIATION: "Linked by an operator",
};

const SOURCE_LABELS = {
  OBSERVATION: "Event",
  PERSON_NOTE: "Profile note",
  SIGHTING_NOTE: "Sighting note",
  NOTE: "Saved note",
  MANUAL_ASSERTION: "Operator link",
  MANUAL_ASSOCIATION: "Operator link",
};

export function evidenceLabel(type) {
  return EVIDENCE_LABELS[type] || "Evidence record";
}

export function evidenceSourceLabel(type) {
  return SOURCE_LABELS[type] || "Source record";
}

export function evidenceCounts(relationship) {
  return Object.entries(relationship.evidence_type_counts || {})
    .map(([type, count]) => `${evidenceLabel(type)} · ${count}`).join(" · ");
}

export function relationshipNames(relationship) {
  const { source_display_name: first, target_display_name: second, directionality } = relationship;
  return [first || "Name unavailable", second || "Name unavailable"].join(directionality === "DIRECTED" ? " → " : " and ");
}

export const PERSON_STATUS_LABELS = { ACTIVE: "Active", ARCHIVED: "Archived", DELETED: "Deleted", MERGED: "Merged" };
export const IDENTITY_LABELS = { IDENTIFIED: "Identified", UNIDENTIFIED: "Unidentified" };
export const RECOGNITION_LABELS = { ENROLLED: "Face enrolled", NO_FACE: "No reference face" };
export const REFERENCE_QUALITY_LABELS = { GOOD: "Good", POOR_ACCEPTED: "Low quality accepted", PROOF_ONLY: "Kept as proof only" };
export const RECORD_STATE_LABELS = { CURRENT: "Current record", HISTORICAL: "Historical record" };
export const DIRECTION_LABELS = { DIRECTED: "One-way note mention", UNDIRECTED: "Applies to both people", MIXED: "Includes one-way note mentions" };
export const GRAPH_ACTION_LABELS = {
  OPEN: "Open profile", EDIT: "Edit details", EDIT_NOTES: "Edit notes", FAVORITE: "Favourite",
  MANAGE_FACES: "Manage photos", ARCHIVE: "Archive", DELETE: "Move to Bin", MERGE: "Merge",
  VIEW_HISTORY: "View history", RESTORE: "Restore", OPEN_CANONICAL: "Open current profile",
};
export const MERGE_STRATEGY_LABELS = { KEEP_SOURCE: "Use this Person’s value", KEEP_TARGET: "Keep the selected Person’s value", COMBINE: "Combine both values" };

export function evidencePeople(item, field = "effective_endpoints") {
  return (item[field] || []).map(id => item.endpoint_display_names?.[id] || "Name unavailable");
}

export function evidenceFinding(item) {
  const [first, second] = evidencePeople(item);
  if (!first || !second) return evidenceLabel(item.evidence_type);
  if (item.evidence_type === "CO_OBSERVED") return `${first} and ${second} were seen together in this Event.`;
  if (item.evidence_type === "NOTE_REFERENCE") return `A note about ${first} mentions ${second}.`;
  if (item.evidence_type === "MANUAL_ASSOCIATION") return `An operator linked ${first} and ${second}.`;
  return `This record concerns ${first} and ${second}.`;
}
