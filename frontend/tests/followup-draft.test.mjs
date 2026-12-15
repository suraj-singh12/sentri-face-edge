import assert from "node:assert/strict";
import test from "node:test";
import nacl from "tweetnacl";
import { readDraft, updateDraft } from "../src/hooks/useFollowupDraft.js";

for (const form of ["queue", "recognize"]) {
  test(`${form} protects legacy entries on restricted startup and keeps them only for the same draft`, () => {
    const recipient = nacl.box.keyPair();
    const key = Buffer.from(recipient.publicKey).toString("base64");
    const legacy = { action: "new", name: "Synthetic", notes: "Keep this", rank: "Draft rank", country: "India" };
    const imported = readDraft(legacy, form, key, false);
    assert.deepEqual(imported.fields, {});
    assert.equal(imported.data.notes, legacy.notes);
    assert.ok(imported.data.identityOperationId);
    assert.doesNotMatch(JSON.stringify(imported), /Draft rank|India/);
    const edited = updateDraft(imported, { ...imported.data, notes: "Edited", rank: "Ignored" }, form, key, false);
    assert.deepEqual(edited.boxes, imported.boxes);
    for (const field of ["rank", "country"]) {
      const bytes = Buffer.from(edited.boxes[field], "base64");
      const result = nacl.box.open(bytes.subarray(56), bytes.subarray(32, 56), bytes.subarray(0, 32), recipient.secretKey);
      assert.deepEqual(JSON.parse(new TextDecoder().decode(result)), [form, edited.data.identityOperationId, field, legacy[field]]);
    }
    for (const changed of [{ identityOperationId: "replacement" }, { personId: "other" }, { draftPersonKey: "other" }]) {
      assert.deepEqual(updateDraft(edited, { ...edited.data, ...changed }, form, key, false).boxes, {});
    }
    const cleared = updateDraft(edited, { ...edited.data, rank: "" }, form, key, true);
    assert.deepEqual(cleared.boxes, { country: edited.boxes.country });
    assert.equal(updateDraft(edited, null, form, key, false).data, null);
  });
}
