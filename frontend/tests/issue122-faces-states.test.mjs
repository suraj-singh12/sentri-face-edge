import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test, { after, before } from "node:test";
import { createServer } from "vite";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

import { matchDisplay, similarityBand, SIMILARITY_BANDS } from "../src/utils.js";

let server;
let faceDecisionCopy;
let SimilarityBand;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  ({ faceDecisionCopy } = await server.ssrLoadModule("/src/components/FaceDecisionSummary.jsx"));
  ({ SimilarityBand } = await server.ssrLoadModule("/src/components/ReviewSuggestion.jsx"));
});
after(async () => { await server?.close(); });

const read = (path) => readFileSync(new URL(`../src/${path}`, import.meta.url), "utf8");

test("Issue #122 A7: calibrated tiers map onto r4's four similarity bands without changing thresholds", () => {
  assert.deepEqual(SIMILARITY_BANDS, { 4: "Strong similarity", 3: "Moderate similarity", 2: "Weak similarity", 1: "Very weak similarity" });
  assert.equal(similarityBand({ classification: "duplicate" }), 4);
  assert.equal(similarityBand({ classification: "strong" }), 4);
  assert.equal(similarityBand({ classification: "likely" }), 3);
  assert.equal(similarityBand({ classification: "possible" }), 2);
  assert.equal(similarityBand({ classification: "unknown" }), 1);
  assert.match(matchDisplay({ classification: "likely" }).guidance, /often a different person/);
  // Classification still comes only from the server's calibrated thresholds.
  const utils = read("utils.js");
  assert.doesNotMatch(utils.slice(utils.indexOf("export function similarityBand"), utils.indexOf("export function matchDisplay")), /score|threshold|0\.\d/);
});

test("Issue #122 A7: decided copy names the saved decision", () => {
  assert.equal(faceDecisionCopy("existing", "Ada").title, "You chose: Ada");
  assert.equal(faceDecisionCopy("new", "Ben").title, "You chose: new person, Ben");
  assert.equal(faceDecisionCopy("exclude").title, "You chose not to use this face");
  assert.match(faceDecisionCopy("skip").caption, /cannot be saved until every face has a decision/);
  assert.match(faceDecisionCopy("existing", "Ada", { firstPhoto: true }).caption, /first photo/);
});

test("Issue #122 A7: Review photos follows r4 face order, shows decided and deferred faces, and keeps safeguards", () => {
  const queue = read("views/QueueView.jsx");
  assert.match(queue, /\[\.\.\.pendingGroups\]\.sort\(\(left, right\) => groupRank\(left\) - groupRank\(right\)\)\[0\]/);
  assert.match(queue, /setViewingFaceId\(face\.face_id\);\s*if \(queueSelectedGroup\) onBack\(\);/);
  assert.match(queue, /<DecidedFace review=\{activeEncounter\}/);
  assert.match(queue, /onDecideNow=\{async \(\) => \{ await onResumeSkipped\(\); setViewingFaceId\(null\); \}\}/);
  assert.match(queue, /editLabel="Change"/);
  // Accepting still goes through the follow-up (sighting) step; nothing is saved until Finish.
  assert.match(queue, /onClick=\{\(\) => \{ scrollToFollowup\(\); onAcceptExisting\(best\); \}\}/);
  for (const key of ["Enter", "N", "B"]) assert.match(queue, new RegExp(`aria-keyshortcuts="${key}"`));
  const recognize = read("views/RecognizeView.jsx");
  // The low-quality choice dialog still guards every action on a bad-quality face.
  assert.match(recognize, /requestFaceAction\("accept", selectedFace\.index\)/);
  assert.match(recognize, /This face is small or blurred, so suggestions are less reliable\./);
  assert.match(read("components/Kbd.jsx"), /aria-hidden="true"/);
});

test("Browse People renders the real percentage before the existing band, without implying certainty", () => {
  const match = { classification: "unknown", score: 0.4271 };
  const rendered = renderToStaticMarkup(createElement(SimilarityBand, { match, showPercentage: true }));
  assert.match(rendered, /sf-band-percent[^>]*>42\.7%<\/span><span class="sf-band-bars"/);
  assert.match(rendered, /Very weak similarity/);
  assert.doesNotMatch(renderToStaticMarkup(createElement(SimilarityBand, { match })), /sf-band-percent/);
  assert.doesNotMatch(renderToStaticMarkup(createElement(SimilarityBand, { match: { classification: "manual", score: 1 }, showPercentage: true })), /sf-band-percent/);
});
