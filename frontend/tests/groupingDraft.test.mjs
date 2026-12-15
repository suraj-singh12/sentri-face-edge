import assert from "node:assert/strict";
import test from "node:test";
import { groupingDetailPlan } from "../src/groupingDraft.js";

const media = id => ({ media_id: id });
const review = (id, ids, details = {}) => ({ review_id: id, media: ids.map(media), event_details: details });

test("reordered allocations retain the exact Event's details", () => {
  const drafts = [review("first", ["a", "b"], { date: "2026-12-03" }), review("second", ["c"])];
  const plan = groupingDetailPlan([[media("c")], [media("b"), media("a")]], drafts);
  assert.deepEqual(plan.map(item => [item.source, item.exact]), [["second", true], ["first", true]]);
});

test("merged entered details require an explicit source", () => {
  const drafts = [review("first", ["a"], { event_occasion: "Briefing" }), review("second", ["b"], { event_occasion: "Training" })];
  assert.equal(groupingDetailPlan([[media("a"), media("b")]], drafts)[0].source, "");
  assert.equal(groupingDetailPlan([[media("a"), media("b")]], drafts, { "a,b": "second" })[0].source, "second");
});

test("split allocations retain details with one overlapping Event", () => {
  const drafts = [review("first", ["a", "b"], { event_occasion: "Briefing" })];
  assert.deepEqual(groupingDetailPlan([[media("a")], [media("b")]], drafts).map(item => item.source), ["first", "new"]);
});
