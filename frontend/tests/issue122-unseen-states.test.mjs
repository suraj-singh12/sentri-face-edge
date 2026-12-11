import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const read = (path) => readFileSync(new URL(`../src/${path}`, import.meta.url), "utf8");

test("Issue #122 A9: compact layouts keep controls inside the window", () => {
  const shell = read("shell.css");
  // An off-screen sr-only label inside a scrolling table widened the whole page by 147 px.
  assert.match(shell, /\.sf-table-wrap \{ position: relative;[^}]*overflow: auto;/);
  assert.match(shell, /@media \(max-width: 420px\) \{\s*\.shell-toolbar:has\(\.shell-people-toolbar:not\(:empty\)\) \.shell-find kbd \{ display: none; \}/);
  const identify = read("identify.css");
  assert.match(identify, /@media \(max-width:560px\) \{ \.batch-nav \{ flex-wrap:wrap;/);
});

test("Issue #122 A9: Removed faces says when the shared search hides faces", () => {
  const people = read("views/PeopleView.jsx");
  assert.match(people, /hiddenBySearch=\{deletedFaces\.length > 0 && !visibleDeletedFaces\.length\}/);
  assert.match(people, /No removed faces match the current search\./);
});

test("Issue #122 A9: People in the sidebar closes the Connections graph", () => {
  const app = read("SentriFaceApp.jsx");
  assert.match(app, /if \(view === "people"\) \{ actions\.closePersonGraph\(\); actions\.peopleBack\(\{ clear: true \}\);/);
});
