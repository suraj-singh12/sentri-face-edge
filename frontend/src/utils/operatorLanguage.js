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
