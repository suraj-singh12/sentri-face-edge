// Issue #124: one in-flight Review photos decision per batch.
//
// Skip for now is a server mutation followed by a read of the batch. The guard is taken
// synchronously when the handler starts, before any request or React render, so a second click,
// a keyboard shortcut or a conflicting decision in the same batch is refused at the handler.
// Each operation records its batch, Event review and group and gets its own ID. Only the
// operation that still holds its batch's guard may release it or change the screen, so a late
// response or `finally` from an older operation cannot reset a newer one, and an operation in one
// batch never locks or unlocks another batch.

export function createDecisionGuard() {
  return { operations: new Map(), sequence: 0 };
}

// Returns the new operation, or null while another decision for the same batch is in flight.
export function acquireDecision(guard, context) {
  if (!context.sessionId || guard.operations.has(context.sessionId)) return null;
  const operation = { ...context, id: ++guard.sequence, phase: "mutating", outcome: null, settledAt: null };
  guard.operations.set(context.sessionId, operation);
  return operation;
}

export function decisionBlocked(guard, sessionId) {
  return Boolean(sessionId && guard.operations.has(sessionId));
}

export function pendingDecision(guard, sessionId) {
  return (sessionId && guard.operations.get(sessionId)) || null;
}

export function ownsDecision(guard, operation) {
  return Boolean(operation && guard.operations.get(operation.sessionId)?.id === operation.id);
}

// The mutation has settled (committed, or with an unknown outcome). The batch must now be read
// back; only a read that starts after `generation` may release the operation.
export function awaitReadBack(guard, operation, outcome, generation) {
  if (!ownsDecision(guard, operation)) return false;
  operation.phase = "reconciling";
  operation.outcome = outcome;
  operation.settledAt = generation;
  return true;
}

export function releaseDecision(guard, operation) {
  if (!ownsDecision(guard, operation)) return false;
  guard.operations.delete(operation.sessionId);
  return true;
}

// A successful read of `sessionId` that started at `generation`. It releases the batch's waiting
// operation only if the read started after that operation's mutation settled.
export function readBackReleases(guard, sessionId, generation) {
  const operation = pendingDecision(guard, sessionId);
  if (!operation || operation.phase !== "reconciling" || !(generation > operation.settledAt)) return null;
  guard.operations.delete(sessionId);
  return operation;
}

// The server answered and refused before writing anything: a validation or stale-state refusal,
// a data conflict, the busy gate, or a sign-in refusal. Anything else (no answer, a timeout, a
// different server error) leaves the outcome unknown, and the batch must be read back.
const REFUSAL_CODES = new Set(["invalid_input", "data_conflict", "engine_busy"]);
export function definitelyRejected(error) {
  if (!Number.isInteger(error?.status) || error.committed) return false;
  return REFUSAL_CODES.has(error.code) || error.status === 401 || error.status === 403;
}
