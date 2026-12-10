import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";


test("signed-in model onboarding browses local files and automates verification", async () => {
  const gate = await readFile(new URL("../src/components/ModelGate.jsx", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/SentriFaceApp.jsx", import.meta.url), "utf8");
  assert.match(gate, /Personal or research/);
  assert.match(gate, /Business or paid use/);
  assert.match(gate, /Choose file…/);
  assert.match(gate, /<SetupSteps current=\{1\} \/>/);
  assert.match(gate, /<AdmissionGate icon=\{IconFaceId\}/);
  assert.match(gate, /\/api\/models\/upload/);
  assert.match(gate, /detector_upload_id/);
  assert.match(gate, /recognizer_upload_id/);
  assert.doesNotMatch(gate, /detector_path|recognizer_path|uploaded\.path/);
  assert.match(gate, /Prepare setup/);
  assert.match(gate, /\/api\/models\/activation\/execute/);
  assert.match(gate, /\/api\/models\/activation\/prepare/);
  assert.match(gate, /candidate_bundles/);
  assert.match(gate, /token: preparation\.token/);
  assert.match(gate, /actionLabel="Activate model"/);
  assert.match(gate, /preparation\?\.expires_at \? `All checks passed · Confirm before/);
  // Issue #122 A8: a failed check asks for both files again and never shows raw runtime text.
  assert.match(gate, /setForm\(\(current\) => \(\{ \.\.\.EMPTY_FORM, organization: current\.organization/);
  assert.match(gate, /onnxruntime\|protobuf\|load model/);
  assert.doesNotMatch(gate, /Prepare a fresh compatibility token|immutable server-owned bundle/);
  assert.doesNotMatch(gate, /actor:/);
  assert.doesNotMatch(gate, /setInterval|setTimeout/);
  assert.match(gate, /You do not need to type a path or create a checksum/);
  assert.match(gate, /researchMatch/);
  assert.match(gate, /create the matching settings automatically/);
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
  assert.match(gate, /<FileButton resetRef=\{resetRef\} onChange=\{\(file\) => \{ resetRef\.current\?\.\(\); onSelect\(file\); \}\}/);
  // Issue #122 A12: the duplicate is a structured code with a candidate reference, not message text.
  assert.doesNotMatch(gate, /existing\[1\]|already exists:\\s/);
  assert.match(gate, /requestError\?\.code === "model_bundle_exists" \? requestError\.payload\?\.candidate_bundle/);
  assert.match(gate, /setCandidateBundle\(existing\)/);
});

test("Issue #122 A12: structured model setup messages are shown as sent, other text is still filtered", async () => {
  const { createServer } = await import("vite");
  const server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  let friendlySetupError, setupErrorText;
  try { ({ friendlySetupError, setupErrorText } = await server.ssrLoadModule("/src/components/ModelGate.jsx")); }
  finally { await server.close(); }
  const plain = setupErrorText({ code: "model_file_unusable", message: "One of the files is not a usable model file. It may be damaged or incomplete." });
  assert.equal(friendlySetupError(plain), "One of the files is not a usable model file. It may be damaged or incomplete.");
  const legacy = setupErrorText({ message: "Load model from /home/me/models/detector.onnx failed: INVALID_PROTOBUF" });
  assert.equal(friendlySetupError(legacy), "One of the files is not a usable model file. It may be damaged or incomplete.");
  assert.doesNotMatch(friendlySetupError("Could not open C:\\Users\\me\\x.onnx"), /Users|\\/);
});
