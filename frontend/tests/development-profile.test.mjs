import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MantineProvider } from "@mantine/core";
import { createServer } from "vite";

// #242: the server, never the browser, selects a simulated source-development profile.
let server, LicensePanel;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  ({ LicensePanel } = await server.ssrLoadModule("/src/views/LicensePanel.jsx"));
});
after(async () => { await server?.close(); });

const render = (status) => renderToStaticMarkup(React.createElement(MantineProvider, {},
  React.createElement(LicensePanel, { license: { status, refresh() {}, activate() {} }, canActivate: true })));
const unenforced = {
  enforced: false, licensed: false, status: "not_enforced", license: null, machine_id: null,
  message: "Licensing is not enforced in this source runtime",
};

for (const [profile, label] of [["civilian", "Civilian"], ["defence", "Defence"]]) {
  test(`${label} development profile is labelled as simulated, not activated`, () => {
    const html = render({ ...unenforced, rank_country: profile === "defence", development_profile: profile });
    assert.match(html, /Activation is not required/);
    assert.match(html, new RegExp(`${label} · Simulated for source development\\. No license is active\\.`));
    assert.doesNotMatch(html, /Activated|Replace license|License ID/);
  });
}

test("omitted development profile keeps the existing unenforced panel", () => {
  const html = render({ ...unenforced, rank_country: true });
  assert.match(html, /No license is needed while licensing is not enforced/);
  assert.doesNotMatch(html, /Simulated for source development/);
});

test("a verified licence shows its own profile even if a development field were present", () => {
  const html = render({
    enforced: true, licensed: true, status: "licensed", rank_country: false, development_profile: "defence",
    license: { license_id: "00000000-0000-4000-8000-000000000000", edition: "commercial", profile: "civilian", license_type: "perpetual", issued_at: "2026-08-16T11:00:00Z", expires_at: null },
  });
  assert.match(html, /Civilian/);
  assert.doesNotMatch(html, /Simulated for source development/);
});

test("shell notice and profile context come only from the server license status", () => {
  const read = (path) => fs.readFileSync(new URL(path, import.meta.url), "utf8");
  const app = read("../src/SentriFaceApp.jsx");
  const sources = [app, read("../src/hooks/useLicenseController.js"), read("../src/views/LicensePanel.jsx")].join("\n");
  assert.match(app, /!license\.status\?\.enforced && \{ civilian: "Civilian", defence: "Defence" \}\[license\.status\?\.development_profile\]/);
  assert.match(app, /id: "development-profile"/);
  assert.match(app, /const rankCountry = Boolean\(license\.status\?\.rank_country\)/);
  assert.doesNotMatch(sources, /development_profile[^\n]*(localStorage|sessionStorage|URLSearchParams|location\.search)/);
  assert.doesNotMatch(sources, /apiPost\([^)]*development/);
});
