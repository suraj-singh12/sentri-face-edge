import assert from "node:assert/strict";
import test from "node:test";
import { profileImageRecords, selectedPhotoRecord } from "../src/peopleMedia.js";

test("two faces from one frame keep distinct samples and reject ambiguous path selection", () => {
  const records = profileImageRecords({
    embeddings: [
      { embedding_id: "left", source_image: "group.png", crop_path: "left.png" },
      { embedding_id: "right", source_image: "group.png", crop_path: "right.png" },
    ],
    encounter_media: [{ media_path: "group.png", observation_ids: ["group-event"] }],
  });
  assert.equal(records.length, 2);
  assert.equal(selectedPhotoRecord(records, "group.png"), null);
  assert.equal(selectedPhotoRecord(records, "left.png").embeddingId, "left");
  assert.equal(selectedPhotoRecord(records, "sample:right").thumbPath, "right.png");
  assert.deepEqual(records[1].observationIds, ["group-event"]);
});

test("shared embedding does not grant control over different Event and Reference media", () => {
  const records = profileImageRecords({
    embeddings: [{ embedding_id: "sample", source_image: "enrollment.png", crop_path: "crop.png" }],
    encounter_media: [{ media_path: "event.png", observation_ids: ["event"] }],
    recognition_references: { references: [
      { reference_id: "ref1", source_image: "enrollment.png", embedding_id: "sample" },
      { reference_id: "ref2", source_image: "second.png", embedding_id: "sample" },
    ] },
  });
  const sample = selectedPhotoRecord(records, "sample:sample");
  const reference = selectedPhotoRecord(records, "reference:ref2");
  const event = selectedPhotoRecord(records, "media:event.png");
  assert.equal(sample.references[0].reference_id, "ref1");
  assert.equal(reference.thumbPath, "second.png");
  assert.equal(reference.sampleMedia, false);
  assert.equal(event.thumbPath, "event.png");
  assert.equal(event.embeddingId, null);
  assert.equal(event.sampleMedia, false);
  assert.deepEqual(event.observationIds, ["event"]);
});

test("Event captions use the assigned observation and leave multiple sources ambiguous", () => {
  const people = {
    encounter_media: [
      { media_path: "one.png", observation_ids: ["own"] },
      { media_path: "multiple.png", observation_ids: ["own", "other"] },
    ],
    sightings: [
      { observation_id: "other", event_occasion: "Unrelated" },
      { observation_id: "own", event_occasion: "Own event", date: "2026-10-05" },
    ],
  };
  const records = profileImageRecords(people);
  assert.equal(selectedPhotoRecord(records, "one.png").event.event_occasion, "Own event");
  assert.equal(selectedPhotoRecord(records, "one.png").event.date, "2026-10-05");
  assert.equal(selectedPhotoRecord(records, "multiple.png").event, undefined);
});
