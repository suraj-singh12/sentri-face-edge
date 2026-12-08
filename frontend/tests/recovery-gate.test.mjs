import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const gate = fs.readFileSync(new URL("../src/components/RecoveryGate.jsx", import.meta.url), "utf8");
const selector = fs.readFileSync(new URL("../src/components/SafetyCopyDriveSelector.jsx", import.meta.url), "utf8");
const app = fs.readFileSync(new URL("../src/SentriFaceApp.jsx", import.meta.url), "utf8");
const bell = fs.readFileSync(new URL("../src/components/ShellNotifications.jsx", import.meta.url), "utf8");

test("skipping the safety copy requires an explicit risk acknowledgement", () => {
  assert.match(gate, /\/api\/recovery\/readiness/);
  assert.match(gate, /<SafetyCopyDriveSelector/);
  assert.match(selector, /\/api\/recovery\/destinations/);
  assert.match(selector, /Connected drives/);
  assert.match(selector, /No eligible drives found/);
  assert.match(gate, /acknowledge_risk: true/);
  assert.match(gate, /Skip for now/);
  assert.match(gate, /my data may not be recoverable without a safety copy/);
  assert.match(gate, /disabled=\{!riskAccepted\}/);
});

test("Safety Copy warnings and backup actions surface in the notification bell", () => {
  assert.match(app, /!state\.profile\.recovery_readiness\?\.ready/);
  assert.match(app, /Your safety copy needs attention/);
  assert.match(app, /owner can check it in Settings/);
  assert.match(app, /<ShellNotifications notices=\{shellNotifications\}/);
  assert.match(app, /action: canOpenSettings/);
  assert.match(app, /Backup recommended[^\n]*actions\.requestBackup/);
  assert.match(bell, /IconBell/);
  assert.match(bell, /<Popover opened=\{opened\}[^>]*trapFocus returnFocus/);
  assert.match(bell, /aria-expanded=\{opened\}/);
  assert.match(bell, /onChange\(false\); action\(\)/);
  assert.match(bell, /shell-notification-popover/);
});
