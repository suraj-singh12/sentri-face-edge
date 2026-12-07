import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const gate = fs.readFileSync(new URL("../src/components/RecoveryGate.jsx", import.meta.url), "utf8");
const selector = fs.readFileSync(new URL("../src/components/SafetyCopyDriveSelector.jsx", import.meta.url), "utf8");
const app = fs.readFileSync(new URL("../src/SentriFaceApp.jsx", import.meta.url), "utf8");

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

test("the application keeps warning until the safety copy is ready", () => {
  assert.match(app, /!state\.profile\.recovery_readiness\?\.ready/);
  assert.match(app, /Your safety copy needs attention/);
  assert.match(app, /owner can check it under Settings/);
  assert.match(app, /className="shell-notice"/);
  assert.match(app, /actions\.setActiveView\("debug"\)/);
  assert.match(app, /shellNotifications/);
  assert.match(app, /IconBell/);
  assert.match(app, /shell-notification-popover/);
  assert.match(app, /<Popover opened=\{notificationsOpen\}/);
  assert.match(app, /trapFocus returnFocus/);
  assert.match(app, /setNotificationsOpen\(\(open\) => !open\)/);
  assert.match(app, /aria-expanded=\{notificationsOpen\}/);
  assert.match(app, /setNotificationsOpen\(false\); actions\.requestBackup\(\)/);
  assert.match(app, /action: canOpenSettings/);
  assert.match(app, /Backup recommended/);
});
