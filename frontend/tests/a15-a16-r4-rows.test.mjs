// A15 and A16 (#123 follow-up): the About & support captions and the Review photos Options row
// use the frozen r4 copy and row anatomy (text on the left, the control on the right).
import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MantineProvider } from "@mantine/core";
import { createServer } from "vite";

let server, AboutSupportPanel, QueueView;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, appType: "custom" });
  ({ AboutSupportPanel } = await server.ssrLoadModule("/src/views/AboutSupportPanel.jsx"));
  ({ QueueView } = await server.ssrLoadModule("/src/views/QueueView.jsx"));
});
after(async () => { await server?.close(); });
const render = (component, props) => renderToStaticMarkup(React.createElement(MantineProvider, {}, React.createElement(component, props)));
const text = (html) => html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

const R4_EMAIL = "Email is the only part of support that leaves this computer, and only when you send it.";
const R4_REPORT = "Version, settings and recent errors. No photos, faces, names or database contents.";

test("A15: the Support captions are r4's, and the email, buttons and permission are unchanged", () => {
  const profile = { application: { version: "2.0.0" } };
  const operator = render(AboutSupportPanel, { profile });
  assert.match(operator, /href="mailto:sentriface-support@gmail\.com"/);
  assert.ok(text(operator).includes(`sentriface-support@gmail.com ${R4_EMAIL}`));
  assert.doesNotMatch(operator, /Developer support from|Diagnostic report/);
  const technician = text(render(AboutSupportPanel, { profile, canSupport: true }));
  assert.ok(technician.includes(`Diagnostic report ${R4_REPORT} Copy report Save support file…`));
  assert.doesNotMatch(technician, /START-HERE|embeddings|recovery codes/);
});

test("A16: Options is r4's row, title and caption first and the labelled switch on the right", () => {
  const html = render(QueueView, { queueSessions: [], queueGroups: [], queueSessionId: "", queueReviewStats: {}, qualityOnly: true });
  const section = html.slice(html.indexOf('class="batch-options'), html.indexOf('class="batch-recent'));
  const title = section.indexOf("Prefer good-quality photos for recognition");
  const caption = section.indexOf("When a person appears in several photos of a batch, the clearest face is the one used to recognise them later. The others are kept as proof.");
  const control = section.indexOf('role="switch"');
  assert.ok(title > 0 && caption > title && control > caption, "text precedes the switch");
  const switchTag = section.slice(section.lastIndexOf("<input", control), section.indexOf(">", control));
  const labelId = /aria-labelledby="([^"]+)"/.exec(switchTag)?.[1];
  const descriptionId = /aria-describedby="([^"]+)"/.exec(switchTag)?.[1];
  assert.ok(labelId && section.includes(`id="${labelId}"`) && descriptionId && section.includes(`id="${descriptionId}"`));
  assert.match(switchTag, /checked=""/);
  assert.doesNotMatch(section, /Prefer quality photos|Low-quality samples/);
  // The existing warning still appears when the preference is off.
  const off = render(QueueView, { queueSessions: [], queueGroups: [], queueSessionId: "", queueReviewStats: {}, qualityOnly: false });
  assert.match(off, /Low-quality samples can produce less reliable matches\./);
});
