import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";


test("signed-in model onboarding browses local files and automates verification", async () => {
  const gate = await readFile(new URL("../src/components/ModelGate.jsx", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/SentriFaceApp.jsx", import.meta.url), "utf8");
  assert.match(gate, /Non-commercial research/);
  assert.match(gate, /Business or paid use/);
  assert.match(gate, /Choose models…/);
  assert.match(gate, /<SetupSteps current=\{1\} \/>/);
  assert.match(gate, /<AdmissionGate icon=\{IconFaceId\}/);
  assert.match(gate, /\/api\/models\/upload/);
  assert.match(gate, /model_upload_ids: ids/);
  assert.doesNotMatch(gate, /detector_upload_id|recognizer_upload_id/);
  assert.doesNotMatch(gate, /detector_path|recognizer_path|uploaded\.path/);
  assert.match(gate, /Check files/);
  assert.match(gate, /\/api\/models\/activation\/execute/);
  assert.match(gate, /\/api\/models\/activation\/prepare/);
  assert.match(gate, /candidate_bundles/);
  assert.match(gate, /token: preparation\.token/);
  assert.match(gate, /Turn on face recognition\?/);
  assert.doesNotMatch(gate, /expires_at|Confirm before/);
  assert.doesNotMatch(gate, /requestError\.message|status\.error\b|form\.detectorName|form\.recognizerName/);
  assert.doesNotMatch(gate, /Prepare a fresh compatibility token|immutable server-owned bundle/);
  assert.doesNotMatch(gate, /actor:/);
  assert.doesNotMatch(gate, /setInterval|setTimeout/);
  assert.doesNotMatch(gate, /researchMatch|insightface|w600k_/i);
  assert.match(gate, /calibration_upload_id: await upload\(settings/);
  assert.doesNotMatch(gate, /digest=\{/);
  assert.doesNotMatch(gate, /Calibration is automatic/);
  assert.doesNotMatch(gate, /Local file path/);
  assert.doesNotMatch(gate, /onDigest/);
  assert.match(gate, /sentriface-models-required/);
  assert.doesNotMatch(gate, /https?:\/\//);
  assert.match(app, /<AuthGate>.*<ModelGate/s);
});

test("Issue #122 review: model files can be chosen again and an identical copy is checked again", async () => {
  const gate = await readFile(new URL("../src/components/ModelGate.jsx", import.meta.url), "utf8");
  assert.match(gate, /resetRef\.current\?\.\(\)/);
  // Issue #122 A12: the duplicate is a structured code with a candidate reference, not message text.
  assert.doesNotMatch(gate, /existing\[1\]|already exists:\\s/);
  assert.match(gate, /failure\.code === "model_bundle_exists" \? failure\.payload\?\.candidate_bundle/);
  assert.match(gate, /setCandidate\(existing\)/);
});

test("Issue #207: a switch requires the confirmed operation and the active files to agree", async () => {
  const { verifiedRecognitionChange } = await import("../src/utils/recognitionCopy.js");
  const plan = { action: "ROLLBACK", bundle: { bundle_id: "before", fingerprint: "checked" } };
  const result = { action: "ROLLBACK", operation_id: "op", committed: true, bundle_id: "before", bundle_fingerprint: "checked" };
  const status = { ready: true, active_bundle: { active_bundle_id: "before", active_fingerprint: "checked" } };
  assert.ok(verifiedRecognitionChange(plan, "op", result, status));
  for (const changed of [{ committed: false }, { action: "ACTIVATE" }, { bundle_id: "other" }, { operation_id: "other" }]) {
    assert.equal(verifiedRecognitionChange(plan, "op", { ...result, ...changed }, status), false);
  }
  for (const changed of [null, { ready: false }, { ready: true, active_bundle: { ...status.active_bundle, active_fingerprint: "changed" } }]) {
    assert.equal(verifiedRecognitionChange(plan, "op", result, changed), false);
  }
});

test("Issue #202: setup, shared errors and activity use trusted display copy", async () => {
  const { recognitionGuidance, requestErrorText } = await import("../src/utils/recognitionCopy.js");
  const { displayActivity } = await import("../src/utils/activityLog.js");
  const error = "DummyVendor /fixture/secret-202.onnx INVALID_PROTOBUF";
  for (const code of ["model_file_missing", "model_unexpected", "models_required", "invalid_input"]) {
    assert.doesNotMatch(requestErrorText({ error, code }, 422), /DummyVendor|fixture|onnx|PROTOBUF/);
  }
  assert.match(recognitionGuidance("model_library_incompatible"), /original face finder and face matching files/);
  const event = { event: "model-file-selected", filename: error, sha256: "a".repeat(64), kind: "recognizer" };
  assert.doesNotMatch(JSON.stringify(displayActivity(event)), /DummyVendor|sha256|recognizer/);
  assert.equal(event.filename, error);
  const failure = { error: "DummyVendor /fixture/private.bin", code: "invalid_input", reason: "invalid_request" };
  assert.doesNotMatch(requestErrorText(failure, 400, "/api/recognize"), /DummyVendor/);
  assert.equal(requestErrorText({ error: "Enter an Event date." }, 400, "/api/photo-review"), "Enter an Event date.");
  assert.equal(displayActivity({ event: "photo-review-completed", occasion: error }).occasion, error);
  assert.doesNotMatch(JSON.stringify(displayActivity({ event: "input-rejected", message: failure.error })), /DummyVendor/);
});

test("Issue #202: keep Attach Media instructions without echoing scan details", async () => {
  const { requestErrorText } = await import("../src/utils/recognitionCopy.js");
  const error = "This image is Reference Only biometric material; upload the original occurrence/scene photograph";
  const refusal = { code: "invalid_input", reason: "invalid_request", error };
  assert.equal(requestErrorText(refusal, 400, "/api/queue-scan"), error);
  const unexpected = { ...refusal, error: error + " /fixture/DummyVendor.bin" };
  assert.doesNotMatch(requestErrorText(unexpected, 400, "/api/queue-scan"), /fixture|DummyVendor/);
});

test("Issue #202: copied report omits file, runtime and nested details while retaining restrictions", async () => {
  const { createServer } = await import("vite");
  const server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  try {
    const { buildDiagnosticReport } = await server.ssrLoadModule("/src/views/AboutSupportPanel.jsx");
    const secret = "DummyVendor /fixture/secret-202.onnx";
    const report = buildDiagnosticReport({
      runtime: "onnx", models: { detector: secret }, application: { version: "3", details: secret },
      model_usage: { licensor: secret, research_only: true }, offline_enforcement: { details: secret },
    }, [{ event: "model-file-selected", filename: secret }, { event: secret }]);
    assert.equal(report.recognition.research_only, true);
    assert.equal(report.events.total, 2);
    assert.doesNotMatch(JSON.stringify(report), /DummyVendor|fixture|onnx|detector|runtime|secret-202/);
  } finally {
    await server.close();
  }
});
