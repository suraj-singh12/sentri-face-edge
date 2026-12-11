import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  DIRECTION_LABELS,
  GRAPH_ACTION_LABELS,
  PERSON_STATUS_LABELS,
  RECOGNITION_LABELS,
  RECORD_STATE_LABELS,
  REFERENCE_QUALITY_LABELS,
  evidenceFinding,
  evidenceLabel,
} from "../src/utils/operatorLanguage.js";

test("evidence labels and note explanations preserve meaning and direction", () => {
  assert.equal(evidenceLabel("CO_OBSERVED"), "Seen together");
  assert.equal(evidenceLabel("NOTE_REFERENCE"), "Mentioned in a note");
  assert.equal(evidenceLabel("MANUAL_ASSOCIATION"), "Linked by an operator");
  assert.equal(evidenceFinding({
    evidence_type: "NOTE_REFERENCE",
    effective_endpoints: ["first", "second"],
    endpoint_display_names: { first: "Asha", second: "Bruno" },
  }), "A note about Asha mentions Bruno.");
});

test("profile and graph labels use explicit operator language", () => {
  assert.equal(REFERENCE_QUALITY_LABELS.PROOF_ONLY, "Kept as proof only");
  assert.equal(REFERENCE_QUALITY_LABELS.POOR_ACCEPTED, "Low quality accepted");
  assert.equal(RECOGNITION_LABELS.NO_FACE, "No reference face");
  assert.equal(PERSON_STATUS_LABELS.ARCHIVED, "Archived");
  assert.equal(RECORD_STATE_LABELS.HISTORICAL, "Historical record");
  assert.equal(GRAPH_ACTION_LABELS.OPEN_CANONICAL, "Open current profile");
  assert.equal(DIRECTION_LABELS.DIRECTED, "One-way note mention");
});

test("Person Graph renders mapped record and evidence labels", async () => {
  const source = await readFile(new URL("../src/views/PersonGraphView.jsx", import.meta.url), "utf8");
  // r4 graph nodes show the portrait and name only; lifecycle and evidence use mapped labels.
  assert.ok(source.includes("evidenceLabel(type)"));
  assert.ok(source.includes("PERSON_STATUS_LABELS[node.lifecycle_status]"));
  assert.ok(!source.includes("{node.biometric_status}"));
  assert.ok(!source.includes("{node.state_indicator}"));
  assert.doesNotMatch(source, />\s*\{node\.lifecycle_status\}/);
  assert.ok(!source.includes("{edge.relationship_type_summary}"));
});
