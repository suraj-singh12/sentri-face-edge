import assert from "node:assert/strict";
import test from "node:test";
import { fileDateHint, fileModifiedDay } from "../src/fileDates.js";

test("file modification hints distinguish missing, shared and differing local dates", () => {
  const day = fileModifiedDay({ lastModified: new Date(2023, 0, 3, 0, 15).getTime() });
  assert.equal(day, "2023-01-03");
  assert.equal(fileModifiedDay({}), null);
  assert.equal(fileDateHint([]), "File modification date unavailable.");
  assert.match(fileDateHint([day, day]), /^File modified on 2023-01-03/);
  assert.match(fileDateHint(["2023-02-21", day, null]), /Different file modification dates \(2023-01-03 to 2023-02-21\).*Some file dates are unavailable.*capture date is unverified/);
});
