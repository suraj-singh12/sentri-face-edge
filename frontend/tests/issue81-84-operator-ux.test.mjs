import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const read = (path) => readFile(new URL(path, import.meta.url), "utf8");

test("Attach Media review keeps target Event context visible", async () => {
  const queue = await read("../src/views/QueueView.jsx");
  assert.match(queue, /<ReviewDecisions review=\{activeEncounter\}/);
  assert.match(queue, /const target = review\.target_observation_id \? review\.event_details : null/);
  assert.match(queue, /Attaching media to \{target\.event_occasion[^\n]*target\.date[^\n]*target\.place_seen/);
  assert.match(queue, /<ReviewFinish[^>]*review=\{activeEncounter\}/);
  assert.match(await read("../src/components/ReviewFinish.jsx"), /Attaching media to [^\n]*event\.event_occasion[^\n]*event\.date[^\n]*event\.place_seen/);
});

test("long Person Notes have an explicit read-only expansion path", async () => {
  const people = await read("../src/views/PeopleView.jsx");
  const css = await read("../src/sentriface-interface.css");
  assert.match(people, /Read full note/);
  assert.match(people, /aria-expanded=\{expanded\}/);
  assert.match(css, /people-profile-note-expanded/);
  assert.match(css, /max-height: none/);
});

test("Person Graph edges are keyboard selectable", async () => {
  const graph = await read("../src/views/PersonGraphView.jsx");
  assert.match(graph, /<g key=\{edge\.edge_id\} role="button" tabIndex=\{0\} aria-label=\{label\}/);
  assert.match(graph, /const label = `Connection between \$\{rootName\} and/);
  assert.match(graph, /event\.key.*Enter.* /s);
  assert.match(graph, /onClick=\{\(event\) => \{ event\.stopPropagation\(\); choose\(\); \}\}/);
});

test("read-only roles see the permission boundary instead of a dead end", async () => {
  const [people, events] = await Promise.all([read("../src/views/PeopleView.jsx"), read("../src/views/EventsView.jsx")]);
  assert.match(people, /Read-only access: profile editing, notes, face management/);
  assert.match(events, /Read-only access\. Adding photos and correcting Events requires the corresponding permission/);
});
