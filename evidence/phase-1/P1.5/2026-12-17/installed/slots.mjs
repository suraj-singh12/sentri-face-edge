import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const { default: worker } = await import(pathToFileURL(resolve("packaging/release/downloads.mjs")));
const pin = { version: "3.0.0", sha256: "c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b" };
const read = name => readFileSync(resolve(process.argv[2], name));
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const name = "release-manifest.json";
const manifest = read(name);
assert.equal(digest(manifest), pin.sha256);
const items = JSON.parse(manifest).assets;
items.push({ name, sha256: pin.sha256, size_bytes: manifest.length });
assert.equal(items.length, 12);
const assets = items.map((item, id) => ({
  id, name: item.name, state: "uploaded", size: item.size_bytes, digest: "sha256:" + item.sha256,
}));
const full_name = "suraj-singh12/sentriface-edge-installers";
const api = "https://api.github.com/repos/" + full_name;
const redirect = "https://release-assets.githubusercontent.com/fixture/";
globalThis.fetch = async (url, options) => {
  if (String(url).startsWith(redirect)) {
    assert.equal(options.headers, undefined);
    assert.equal(options.redirect, "error");
    return new Response(read(items[Number(String(url).slice(redirect.length))].name));
  }
  assert.equal(options.headers.Authorization, "Bearer fixture");
  if (url === api) return Response.json({ full_name, private: true });
  if (url === api + "/releases/tags/v3.0.0") {
    return Response.json({ assets, tag_name: "v3.0.0", draft: false, prerelease: true });
  }
  const id = assets.findIndex(asset => url === api + "/releases/assets/" + asset.id);
  assert.ok(id >= 0);
  return Response.redirect(redirect + id, 302);
};
for (const slot of ["latest", "previous"]) {
  const env = { DOWNLOADS_ENABLED: "true", APPROVED_RELEASES: JSON.stringify({ [slot]: pin }), GITHUB_TOKEN: "fixture" };
  const get = path => worker.fetch(new Request("https://downloads.sentriface.in/" + path), env);
  const page = await (await get("")).text();
  for (const item of items) {
    const route = slot + "/" + item.name;
    assert.ok(page.includes("/" + route));
    const result = await get(route);
    assert.equal(result.status, 200);
    assert.equal(result.headers.get("location"), null);
    assert.equal(result.headers.get("cache-control"), "no-store");
    const bytes = await result.arrayBuffer();
    assert.equal(bytes.byteLength, item.size_bytes);
    assert.equal(digest(Buffer.from(bytes)), item.sha256);
    console.log(route, bytes.byteLength, item.sha256);
  }
}
