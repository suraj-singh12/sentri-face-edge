// Gallery records identify a displayed source and one explicitly selected sample.
// A media-only Event never borrows an enrollment face for management actions.
export function profileImageRecords(payload) {
  const records = [];
  const references = payload.recognition_references?.references || [];
  const events = new Map((payload.encounter_media || []).map(media => [media.media_path, media.observation_ids || []]));
  for (const sample of payload.embeddings || []) {
    const path = sample.source_image || sample.crop_path;
    if (!path) continue;
    records.push({
      key: `sample:${sample.embedding_id}`,
      path,
      thumbPath: sample.crop_path || path,
      embeddingId: sample.embedding_id,
      qualityScore: sample.quality_score,
      recognitionState: sample.recognition_state,
      createdAt: sample.created_at,
      faceOrigins: sample.face_origins || [{ face_origin: "UNKNOWN_LEGACY" }],
      observationIds: events.get(path) || [],
      references: references.filter(reference => reference.embedding_id === sample.embedding_id && reference.source_image === sample.source_image),
      sampleMedia: true,
    });
  }
  for (const reference of references) {
    const path = reference.source_image;
    if (!path || records.some(record => record.references?.includes(reference))) continue;
    records.push({
      key: `reference:${reference.reference_id}`,
      path,
      thumbPath: path,
      embeddingId: reference.embedding_id,
      createdAt: reference.created_at,
      faceOrigins: [{ face_origin: "STANDALONE_ENROLLMENT" }],
      references: [reference],
      sampleMedia: false,
    });
  }
  const representedPaths = new Set(records.map(record => record.path));
  for (const [path, observationIds] of events) {
    if (!path || representedPaths.has(path)) continue;
    records.push({
      key: `media:${path}`,
      path,
      thumbPath: path,
      embeddingId: null,
      observationIds,
      faceOrigins: [{ face_origin: "ENCOUNTER" }],
      sampleMedia: false,
    });
  }
  const sightings = new Map((payload.sightings || []).map(sighting => [sighting.observation_id, sighting]));
  return records.map(record => ({
    ...record,
    event: record.observationIds?.length === 1 ? sightings.get(record.observationIds[0]) : undefined,
  }));
}

export function selectedPhotoRecord(records, selected) {
  if (!selected) return records[0] || null;
  const exact = records.find(record => record.key === selected);
  if (exact) return exact;
  // Compatibility for a previously selected path is safe only if unambiguous.
  const matches = records.filter(record => record.path === selected || record.thumbPath === selected);
  return matches.length === 1 ? matches[0] : null;
}
