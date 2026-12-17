import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const { default: worker } = await import(pathToFileURL(resolve("packaging/release/downloads.mjs")));
const read = name => readFileSync(resolve(process.argv[2], name));
const manifest = read("release-manifest.json");
const checksums = read("SHA256SUMS.txt");
const assets = JSON.parse(manifest).assets.map((item, index) => ({
  id: index + 1, name: item.name, state: "uploaded",
  size: item.size_bytes, digest: "sha256:" + item.sha256,
}));
const checksumId = assets.find(item => item.name === "SHA256SUMS.txt").id;
assert.equal(assets.length, 11);
assets.push({
  name: "release-manifest.json", state: "uploaded", size: manifest.length,
  digest: "sha256:" + createHash("sha256").update(manifest).digest("hex"), id: 12,
});
const full_name = "suraj-singh12/sentriface-edge-installers";
const api = "https://api.github.com/repos/" + full_name;
const location = "https://release-assets.githubusercontent.com/fixture";
let privateRepo = true;
globalThis.fetch = async (url, options) => {
  if (String(url) === location) {
    assert.equal(options.headers, undefined);
    return new Response(checksums);
  }
  assert.equal(options.headers.Authorization, "Bearer fixture");
  if (url === api) return Response.json({ full_name, private: privateRepo });
  if (url === api + "/releases/tags/v3.0.0") {
    return Response.json({ assets, tag_name: "v3.0.0", draft: false, prerelease: true });
  }
  if (url === api + "/releases/assets/12") return new Response(manifest);
  assert.equal(url, api + "/releases/assets/" + checksumId);
  return Response.redirect(location, 302);
};
const run = () => worker.fetch(new Request("https://downloads.sentriface.in/verify-checksum"),
  { GITHUB_TOKEN: "fixture" });
const response = await run();
assert.equal(response.status, 200);
console.log(response.status, await response.text());
checksums[0] ^= 1;
assert.equal((await run()).status, 502);
checksums[0] ^= 1;
privateRepo = false;
assert.equal((await run()).status, 502);
console.log("Changed checksum and public repository each returned 502.");
