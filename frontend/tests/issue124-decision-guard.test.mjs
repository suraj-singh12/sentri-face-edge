// Issue #124: the Review photos decision guard, at the controller boundary.
import assert from "node:assert/strict";
import test from "node:test";

import {
  acquireDecision, awaitReadBack, createDecisionGuard, decisionBlocked, definitelyRejected,
  ownsDecision, readBackReleases, releaseDecision,
} from "../src/queueDecisionGuard.js";

const skip = (sessionId = "batch-1", groupId = "group-a") => ({ kind: "skip", sessionId, groupId, reviewId: "review-1" });

test("a second dispatch before any render is refused while the first decision is in flight", () => {
  const guard = createDecisionGuard();
  const first = acquireDecision(guard, skip());
  assert.ok(first);
  // A double click, the S shortcut or New person arrives in the same task: nothing has rendered.
  assert.equal(acquireDecision(guard, skip()), null);
  assert.equal(acquireDecision(guard, skip("batch-1", "group-b")), null);
  assert.equal(decisionBlocked(guard, "batch-1"), true);
  // Other batches and screens are not frozen.
  assert.equal(decisionBlocked(guard, "batch-2"), false);
  assert.equal(decisionBlocked(guard, ""), false);
  assert.equal(releaseDecision(guard, first), true);
  assert.equal(decisionBlocked(guard, "batch-1"), false);
  assert.ok(acquireDecision(guard, skip()));
});

test("each batch has its own decision; one batch never locks or releases another", () => {
  const guard = createDecisionGuard();
  const first = acquireDecision(guard, skip("batch-1"));
  // The operator opens another batch and skips there before the first response arrives.
  const second = acquireDecision(guard, skip("batch-2", "group-x"));
  assert.ok(first && second && second.id !== first.id);
  assert.equal(decisionBlocked(guard, "batch-1"), true);
  assert.equal(decisionBlocked(guard, "batch-2"), true);
  // The first batch's response arrives: it releases only its own batch.
  assert.equal(releaseDecision(guard, first), true);
  assert.equal(decisionBlocked(guard, "batch-1"), false);
  assert.equal(ownsDecision(guard, second), true);
  assert.equal(readBackReleases(guard, "batch-1", 99), null);
  assert.equal(decisionBlocked(guard, "batch-2"), true);
  assert.equal(releaseDecision(guard, second), true);
  assert.equal(acquireDecision(guard, { kind: "skip", sessionId: "", groupId: "g" }), null);
});

test("a stale completion or finally cannot release or settle a newer operation in the same batch", () => {
  const guard = createDecisionGuard();
  const older = acquireDecision(guard, skip());
  assert.equal(awaitReadBack(guard, older, "committed", 3), true);
  // A newer read (Try again, or a refresh) settles it before its own read-back returns ...
  assert.equal(readBackReleases(guard, "batch-1", 5), older);
  // ... and the operator skips the next face.
  const newer = acquireDecision(guard, skip("batch-1", "group-b"));
  assert.ok(newer);
  // The older operation's late continuation and `finally` change nothing.
  assert.equal(ownsDecision(guard, older), false);
  assert.equal(releaseDecision(guard, older), false);
  assert.equal(awaitReadBack(guard, older, "uncertain", 9), false);
  assert.equal(ownsDecision(guard, newer), true);
  assert.equal(newer.phase, "mutating");
  assert.equal(readBackReleases(guard, "batch-1", 99), null);
  assert.equal(decisionBlocked(guard, "batch-1"), true);
});

test("a settled decision is released only by a read of its batch that started afterwards", () => {
  const guard = createDecisionGuard();
  const operation = acquireDecision(guard, skip());
  // Reads finishing while the request is still in flight do not release it.
  assert.equal(readBackReleases(guard, "batch-1", 50), null);
  assert.equal(awaitReadBack(guard, operation, "committed", 7), true);
  assert.equal(decisionBlocked(guard, "batch-1"), true);
  // A read that started before the request finished, or a read of another batch, is not proof.
  assert.equal(readBackReleases(guard, "batch-1", 7), null);
  assert.equal(readBackReleases(guard, "batch-2", 8), null);
  assert.equal(decisionBlocked(guard, "batch-1"), true);
  // The read-back (or a later Try again) settles it, exactly once.
  assert.equal(readBackReleases(guard, "batch-1", 8), operation);
  assert.equal(operation.outcome, "committed");
  assert.equal(readBackReleases(guard, "batch-1", 9), null);
  assert.equal(decisionBlocked(guard, "batch-1"), false);
});

test("only an answered refusal counts as a definite failure; anything else is read back", () => {
  const answered = (status, code, extra = {}) => Object.assign(new Error("refused"), { status, code, ...extra });
  assert.equal(definitelyRejected(answered(400, "invalid_input")), true);
  assert.equal(definitelyRejected(answered(409, "data_conflict")), true);
  assert.equal(definitelyRejected(answered(503, "engine_busy")), true);
  assert.equal(definitelyRejected(answered(401, "authentication_required")), true);
  assert.equal(definitelyRejected(answered(403, "window_inactive")), true);
  // The server may already have committed these, or never answered.
  assert.equal(definitelyRejected(answered(400, undefined)), false);
  assert.equal(definitelyRejected(answered(500, undefined)), false);
  assert.equal(definitelyRejected(answered(503, undefined)), false);
  assert.equal(definitelyRejected(answered(409, "data_conflict", { committed: true })), false);
  assert.equal(definitelyRejected(Object.assign(new Error("timeout"), { code: "request_timeout" })), false);
  assert.equal(definitelyRejected(new TypeError("Failed to fetch")), false);
  assert.equal(definitelyRejected(null), false);
});
