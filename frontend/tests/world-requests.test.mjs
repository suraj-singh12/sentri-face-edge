import assert from "node:assert/strict";
import test from "node:test";
import { createWorldReader } from "../src/utils/worldRequests.js";

test("shared World reads isolate cancellation and bind revision, as_of and reader lifetime", async () => {
  const calls = [];
  const get = (path, { signal }) => new Promise(resolve => calls.push({ path, signal, resolve }));
  const reader = createWorldReader(get);
  const req = (read, suffix, signal) => read("/api/world-graph?version=2&" + suffix, { signal, silent: true });
  const a = new AbortController(), b = new AbortController(), c = new AbortController();
  const query = "revision=g1&as_of=1";
  const first = req(reader, query, a.signal);
  const second = req(reader, query, b.signal);
  const third = req(reader, "revision=g2&as_of=1", c.signal);
  const separate = req(createWorldReader(get), query, c.signal);
  assert.equal(calls.length, 3);
  a.abort();
  await assert.rejects(first, { name: "AbortError" });
  assert.equal(calls[0].signal.aborted, false);
  calls[0].resolve("current");
  assert.equal(await second, "current");
  c.abort();
  await Promise.all([third, separate].map(p => assert.rejects(p, { name: "AbortError" })));
  assert.ok(calls.slice(1).every(call => call.signal.aborted));
  const fresh = req(reader, query, b.signal);
  assert.equal(calls.length, 4);
  calls[3].resolve("fresh");
  assert.equal(await fresh, "fresh");
});
