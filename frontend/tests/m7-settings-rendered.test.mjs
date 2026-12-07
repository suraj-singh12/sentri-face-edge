import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MantineProvider } from "@mantine/core";
import { createServer } from "vite";

let server, DebugView, AboutSupportPanel, MachineProfilePanel;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  ({ DebugView } = await server.ssrLoadModule("/src/views/DebugView.jsx"));
  ({ AboutSupportPanel } = await server.ssrLoadModule("/src/views/AboutSupportPanel.jsx"));
  ({ MachineProfilePanel } = await server.ssrLoadModule("/src/views/MachineProfilePanel.jsx"));
});
after(async () => { await server?.close(); });
const render = (component, props) => renderToStaticMarkup(React.createElement(MantineProvider, {}, React.createElement(component, props)));
const roles = {
  viewer: ["view", "recognize"],
  operator: ["view", "recognize", "add"],
  custodian: ["view", "recognize", "add", "destroy", "backups", "backup_delete"],
  technician: ["view", "recognize", "backups", "technical"],
  administrator: ["view", "recognize", "add", "destroy", "backups", "backup_delete", "technical", "administer", "database_restore", "recovery", "license_administer"],
};
for (const [role, capabilities] of Object.entries(roles)) {
  test(`${role} receives only capability-authorized Settings sections`, () => {
    const html = render(DebugView, { capabilities, currentUser: { username: role, roles: [role] } });
    const nav = html.match(/<nav\b[^]*?<\/nav>/)?.[0];
    assert.ok(nav);
    assert.match(nav, /General/);
    assert.match(nav, /About &amp; support/);
    assert.equal(nav.includes("Backups &amp; restore"), capabilities.includes("backups"));
    assert.equal(nav.includes("User accounts"), capabilities.includes("administer"));
    assert.equal(nav.includes("Integrity &amp; recovery"), capabilities.includes("recovery"));
    assert.equal(nav.includes("System details"), capabilities.includes("technical"));
    assert.equal(nav.includes("Activity log"), capabilities.includes("technical"));
    assert.equal(nav.includes("License &amp; activation"), capabilities.includes("backups") || capabilities.includes("technical"));
    assert.match(html, /Change password/);
    const limited = role === "viewer" || role === "operator";
    assert.equal(html.includes("Lock SentriFace"), !limited);
    assert.equal(html.includes('aria-label="Privacy"'), !limited);
    assert.match(html, /Theme/);
  });
}
test("combined roles preserve the union of Settings sections", () => {
  const html = render(DebugView, { capabilities: [...new Set([...roles.operator, ...roles.technician])], currentUser: { username: "combined", roles: ["operator", "technician"] } });
  assert.match(html, /Activity log/);
  assert.match(html, /Backups &amp; restore/);
  assert.doesNotMatch(html, /Integrity &amp; recovery|User accounts/);
});
test("personal About exposes version and contact without privileged diagnostics", () => {
  const profile = { application: { version: "2.0.0" }, models: { detector: "secret-model.onnx" }, data_dir: "/private/data" };
  const html = render(AboutSupportPanel, { profile });
  assert.match(html, /2\.0\.0/);
  assert.match(html, /sentriface-support@gmail.com/);
  assert.doesNotMatch(html, /Copy diagnostic report|Export support package|secret-model|private\/data/);
  const technical = render(AboutSupportPanel, { profile, canSupport: true });
  assert.match(technical, /Copy diagnostic report/);
  assert.match(technical, /Export support package/);
  assert.doesNotMatch(technical, /Support diagnostics|Models in use|secret-model/);
});
test("ordinary System details omits technical clutter and gates configuration", () => {
  const profile = { hardware: {}, recovery: {}, data_dir: "/private/data", models: { detector: "secret-model.onnx" } };
  const technical = render(MachineProfilePanel, { profile });
  assert.doesNotMatch(technical, /Change safety-copy folder|Browse|Runtime limits|Matching policy|Recognition models|private\/data|secret-model/);
  const administrator = render(MachineProfilePanel, { profile, canConfigureRecovery: true });
  assert.match(administrator, /Change safety-copy folder/);
  assert.match(administrator, /Keep your existing recovery code when changing drives/);
});
