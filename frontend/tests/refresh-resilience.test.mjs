import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const appData = fs.readFileSync(new URL("../src/hooks/useAppData.js", import.meta.url), "utf8");
const app = fs.readFileSync(new URL("../src/SentriFaceApp.jsx", import.meta.url), "utf8");

test("contextual Retry is bounded and visibly reports progress", () => {
  assert.match(appData, /refreshAll\(\{ timeoutMs: 8_000, silent: true, includeProfile: true, force: true \}\)/);
  assert.match(appData, /setRefreshing\(true\)/);
  assert.match(appData, /finally \{\s*setRefreshing\(false\)/);
  assert.match(app, /state\.connectionError[\s\S]*loading=\{state\.refreshing\}[\s\S]*actions\.reloadAppData\)\}>Retry/);
});
