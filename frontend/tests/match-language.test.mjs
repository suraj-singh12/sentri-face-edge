import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { formatSimilarityPercent, matchDisplay, recognitionText } from "../src/utils.js";


test("identity matches use calibrated plain-language tiers without numeric scores", () => {
  // Issue #122 A7: the calibrated tiers are shown as r4's similarity bands.
  const cases = [
    ["strong", "Ada · Strong similarity", "Strong similarity", 4],
    ["duplicate", "Ada · Strong similarity", "Strong similarity", 4],
    ["likely", "Ada · Moderate similarity", "Moderate similarity", 3],
    ["possible", "Ada · Weak similarity", "Weak similarity", 2],
    ["weak", "Ada · Very weak similarity", "Very weak similarity", 1],
    ["unknown", "Ada · Very weak similarity", "Very weak similarity", 1],
  ];
  for (const [classification, expected, badge, band] of cases) {
    const match = { name: "Ada", is_known: true, classification };
    assert.equal(recognitionText(match), expected);
    const display = matchDisplay(match);
    assert.equal(display.badge, badge);
    assert.equal(display.band, band);
    assert.equal("stars" in display, false);
    assert.doesNotMatch(`${expected} ${display.badge} ${display.guidance}`, /confidence|probability|\d+\.\d+|\d\/5/i);
  }
  assert.equal(matchDisplay({ classification: "manual" }).band, null);
  assert.equal(recognitionText({ is_known: false }), "New Person");
  const suggestion = fs.readFileSync(new URL("../src/components/ReviewSuggestion.jsx", import.meta.url), "utf8");
  assert.match(suggestion, /Similarity is a measure of likeness, not a probability\./);
  assert.match(suggestion, /className="sf-band-bars" aria-hidden="true"/);
});

test("recognition screens outside Browse People do not render raw similarity numbers", () => {
  const shared = fs.readFileSync(new URL("../src/components/Shared.jsx", import.meta.url), "utf8");
  const queue = fs.readFileSync(new URL("../src/views/QueueView.jsx", import.meta.url), "utf8");
  const recognize = fs.readFileSync(new URL("../src/views/RecognizeView.jsx", import.meta.url), "utf8");
  assert.doesNotMatch(shared, /score\.toFixed|similarity score|Cosine similarity/i);
  assert.doesNotMatch(queue, /score\.toFixed|similarity \{/i);
  assert.doesNotMatch(recognize, /score\.toFixed|similarity \{/i);
  assert.match(recognize, /Nobody on file looks similar to this face\. Add them as a new person, or look through People yourself\./);
  assert.match(recognize, /Browse People/);
});


test("Browse People percentages show returned cosine similarity, never an invented score", () => {
  const format = score => formatSimilarityPercent({ classification: "unknown", score });
  assert.equal(format(0.4271), "42.7%");
  assert.equal(format(0.7312), "73.1%");
  assert.equal(format(0), "0.0%");
  assert.equal(format(-0.052), "-5.2%");
  assert.equal(format(1.0000001), "100.0%");
  for (const score of [undefined, null, NaN, Infinity, "0.42", 1.5]) assert.equal(format(score), null);
  for (const classification of ["draft", "manual"]) {
    assert.equal(formatSimilarityPercent({ classification, score: 1 }), null);
  }
  const picker = fs.readFileSync(new URL("../src/components/ReviewPeoplePicker.jsx", import.meta.url), "utf8");
  const suggestion = fs.readFileSync(new URL("../src/components/ReviewSuggestion.jsx", import.meta.url), "utf8");
  assert.match(picker, /<SimilarityBand match=\{person.match\} showPercentage \/>/);
  assert.match(picker, /Percentages show similarity, not the chance of an identity match\./);
  assert.match(picker, /"No score — manual choice" : "Not suggested"/);
  assert.match(suggestion, /showPercentage = false/);
  assert.match(suggestion, /sf-band-percent[^]*sf-band-bars/);
});
