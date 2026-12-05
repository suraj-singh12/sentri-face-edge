import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { browsePeopleCandidates, inspectionPeople } from "../src/utils/profileBrowse.js";

const read = async (path) => readFile(new URL(path, import.meta.url), "utf8");

test("inspection keeps the selected face's suggestions first and includes other active profiles", () => {
  const people = ["A", "Z", "M", "B"].map(name => ({ name, person_id: name, lifecycle_status: "ACTIVE" }));
  people.push({ name: "C", person_id: "C", lifecycle_status: "ARCHIVED" });
  assert.deepEqual(inspectionPeople(people, [{ person_id: "Z" }, { person_id: "M" }]).map(p => p.name),
    ["Z", "M", "A", "B"]);
});

test("Browse keeps ranked biometric order, retains manual-only enrolled profiles, and shows actual NO_FACE profiles separately", () => {
  const ranked = [
    { person_id: "b", name: "B", biometric_status: "ENROLLED", match: { rank: 1, score: 0.9 } },
    { person_id: "n", name: "No Face", biometric_status: "NO_FACE", match: null },
    { person_id: "proof", name: "Proof Only", biometric_status: "ENROLLED", match: null },
    { person_id: "a", name: "A", biometric_status: "ENROLLED", match: { rank: 3, score: 0.8 } },
  ];
  assert.deepEqual(browsePeopleCandidates(ranked, [], "biometric"), [ranked[0], ranked[2], ranked[3]]);
  const people = [
    { person_id: "proof", name: "Proof Only", lifecycle_status: "ACTIVE", biometric_status: "ENROLLED" },
    { person_id: "z", name: "Zed", lifecycle_status: "ACTIVE", biometric_status: "NO_FACE" },
    { person_id: "archived", name: "Archived", lifecycle_status: "ARCHIVED", biometric_status: "NO_FACE" },
    { person_id: "a", name: "Alice", lifecycle_status: "ACTIVE", biometric_status: "NO_FACE" },
  ];
  assert.deepEqual(browsePeopleCandidates(ranked, people, "no_face").map((item) => item.person_id), ["a", "z"]);
});

test("both review surfaces expose the same profile selector and proof-only duplicate choice", async () => {
  for (const view of ["RecognizeView.jsx", "QueueView.jsx"]) {
    const source = await read(`../src/views/${view}`);
    assert.match(source, /<ReviewPeoplePicker/);
    assert.match(source, /Possible existing profile/);
    assert.match(source, /Create new Person anyway/);
  }
  for (const controller of ["useRecognizeController.js", "useQueueController.js"]) {
    const source = await read(`../src/hooks/${controller}`);
    assert.match(source, /apiPost\("\/api\/proof-only-duplicate-check"/);
    assert.match(source, /proof_only_duplicate_override: createAnyway/);
  }
});

test("Events reads use one bounded backend query; corrections are explicit", async () => {
  const [events, appData, people] = await Promise.all([
    read("../src/views/EventsView.jsx"),
    read("../src/hooks/useAppData.js"),
    read("../src/views/PeopleView.jsx"),
  ]);
  assert.match(appData, /apiGet\(`\/api\/encounters\?/);
  assert.match(events, /Every recorded occasion, newest first/);
  assert.match(events, /Selected mentions record a reference to a Person\. Attendance is listed below/);
  assert.match(events, /Mentioned · /);
  assert.match(people, /<Tabs\.Panel value="sightings">[\s\S]*label="Status"[\s\S]*personEventFilters\.person_status/);
  assert.doesNotMatch(people, /<Tabs\.Tab value="events">/);
  assert.match(people, /person_status/);
});

test("People separates Archived from Bin; deleted people restore from Bin without opening", async () => {
  const view = await read("../src/views/PeopleView.jsx");
  const sidebar = await read("../src/components/ShellSidebar.jsx");
  assert.match(sidebar, /\["archived", "Archived"[^\n]*\n\s*\["bin", "Bin"/);
  assert.match(view, /archivedPeople\.filter\(\(person\) => !isBinned\(person\)\)/);
  assert.match(view, /archivedPeople\.filter\(isBinned\)/);
  assert.match(view, /person\.recovery_status === "RECOVERABLE"/);
  assert.match(view, /recoverable && personAllows\(person, "RESTORE"\)/);
  assert.match(view, /onRestore\(restoreTarget\.person_id, \{ openProfile: false \}\)/);
  assert.doesNotMatch(view, /permanently\?/);
  assert.doesNotMatch(view, /Delete entire profile/);
  const controller = await read("../src/hooks/usePeopleController.js");
  assert.match(controller, /moved to Bin/);
  assert.doesNotMatch(controller, /The identity is deleted from active use/);
});
