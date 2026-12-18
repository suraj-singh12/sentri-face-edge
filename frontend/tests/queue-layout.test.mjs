import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const queue = fs.readFileSync(new URL("../src/views/QueueView.jsx", import.meta.url), "utf8");
const picker = fs.readFileSync(new URL("../src/components/ReviewPeoplePicker.jsx", import.meta.url), "utf8");
const css = fs.readFileSync(new URL("../src/sentriface-interface.css", import.meta.url), "utf8");

test("incoming review photos and Encounter actions use one reachable page scroll", () => {
  assert.match(queue, /queue-review-panel queue-incoming-panel/);
  assert.match(css, /Review Photos uses the page scroll[\s\S]*\.queue-photo-selection-grid\s*\{\s*flex:\s*none;/s);
  assert.match(css, /\.queue-review-actionbar\s*\{\s*position:\s*sticky;\s*bottom:\s*12px;/s);
  assert.match(css, /\.queue-face-image-wrap img\s*\{[^}]*max-height:\s*200px;/s);
  assert.match(queue, /aria-label="Current face boundary"/);
  assert.match(queue, /naturalWidth[\s\S]*naturalHeight[\s\S]*100 \* box\.x \/ dimensions\.width/);
  assert.match(queue, /face\.source_image \|\| face\.image_path \|\| face\.crop_path/);
});

test("comparison identity card and photo grid cannot collapse into each other", () => {
  assert.match(css, /\.queue-reference-person\s*\{[^}]*flex:\s*0 0 auto;[^}]*min-height:\s*76px;/s);
  assert.match(css, /\.queue-compare-overview\s*>\s*\.mantine-Grid-root\s*\{[^}]*flex:\s*0 0 auto;/s);
});

test("weak queue matches use a human-controlled People picker", () => {
  assert.match(queue, /automaticBest[\s\S]*automaticKnown[\s\S]*weakMatch/);
  // Issue #122 A7: a below-threshold candidate shows r4's lowest band rather than "Weak match".
  assert.match(picker, /person\.match \? <SimilarityBand match=\{person\.match\} showPercentage \/>/);
  assert.match(picker, /No score — manual choice/);
  assert.match(queue, />Browse People</);
  assert.match(queue, /<ReviewPeoplePicker/);
  assert.match(picker, />New person</);
  assert.match(picker, /browsePeopleCandidates/);
  assert.match(queue, /setManualPerson\(null\);[\s\S]*onGalleryBack\(\);[\s\S]*onNewPerson\(\);/);
  assert.match(picker, /below-threshold \("unknown"\) candidate shows r4's lowest band/);
  assert.match(picker, /Inspect \$\{person\.name\}/);
  assert.match(queue, /if \(!best\) \{\s*openPeoplePicker\(\);\s*return;\s*\}/);
  assert.match(queue, /scrollToFollowup\(\);\s*onAcceptExisting\(best\);/);
  assert.match(queue, /disabled=\{!selectedCount \|\| accepted\}/);
  assert.match(queue, /const choosePerson = \(person\) => \{\s*onSelectExisting\(\);/);
  assert.match(queue, /Compare photos/);
  assert.match(queue, /Exact match/);
  assert.match(queue, /Possible match/);
  assert.match(queue, /Recognition review/);
  assert.match(queue, /No match found/);
  assert.match(queue, /Recognition score \$\{score\}%/);
  assert.match(css, /queue-suggestion-review/);
  assert.match(css, /queue-suggestion-initials/);
  assert.doesNotMatch(queue, /face\?\.crop_path \|\| face\?\.source_image/);
  assert.match(css, /\.queue-person-picker-card\s*\{[^}]*min-height:\s*210px;/s);
  assert.match(css, /\.queue-person-picker-photo\s*\{[^}]*height:\s*132px;/s);
});

test("batch preparation shows live progress and a cancellable focused dialog", () => {
  const preparation = fs.readFileSync(new URL("../src/components/PhotoPreparation.jsx", import.meta.url), "utf8");
  assert.match(queue, /<Modal opened=\{active && processing\} title="Preparing photos"/);
  assert.match(queue, /<PhotoPreparation progress=\{queueProgress\} onCancel=\{onCancelProcessing\}/);
  assert.match(preparation, /<progress [^>]*aria-label="Preparing photos"/);
  assert.match(preparation, /role="status"/);
  assert.match(preparation, /disabled=\{status !== "running"\} onClick=\{onCancel\}>Cancel processing/);
});
