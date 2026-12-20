// Node 22+, run from the checkout. One local fixture, zero production requests.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { createReadStream, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { Readable } from "node:stream";
import { pathToFileURL } from "node:url";

// Node lacks the Cloudflare Workers DigestStream API.
crypto.DigestStream = class extends WritableStream {
  constructor(algorithm) {
    const digest = createHash(algorithm);
    const result = Promise.withResolvers();
    super({
      write(chunk) { digest.update(chunk); },
      close() { result.resolve(digest.digest()); },
    });
    this.digest = result.promise;
  }
};

const worker = (await import(pathToFileURL(resolve("packaging/release/downloads.mjs")))).default;
const directory = process.argv[2];
const origin = "https://downloads.sentriface.in";
const repo = "suraj-singh12/sentriface-edge-installers";
const api = "https://api.github.com/repos/" + repo;
const name = "release-manifest.json";
const original = readFileSync(join(directory, name));
const receipt = JSON.parse(original);
assert.equal(receipt.product, "edge");
assert.equal(receipt.qualification.publishable, false);
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const pin = {version: receipt.version, sha256: hash(original)};
const env = {GITHUB_TOKEN: "fixture", DOWNLOADS_ENABLED: "true"};
const request = path => worker.fetch(new Request(origin + path), env);
let bytes = original;
const assets = receipt.assets.map((item, i) => ({
  id: i + 2, name: item.name, digest: "sha256:" + item.sha256, size: item.size_bytes, state: "uploaded",
}));
globalThis.fetch = async (url, options) => {
  assert.equal(options.redirect, "manual");
  if (url === api) return Response.json({full_name: repo, private: true});
  if (url === api + "/releases/tags/" + receipt.tag) {
    const manifest = {id: 1, name, digest: "sha256:" + pin.sha256, size: bytes.length, state: "uploaded"};
    return Response.json({tag_name: receipt.tag, draft: false, prerelease: true, assets: [manifest, ...assets]});
  }
  if (url === api + "/releases/assets/1") return new Response(bytes);
  const item = assets.find(a => url === api + "/releases/assets/" + a.id);
  assert.ok(item);
  return new Response(Readable.toWeb(createReadStream(join(directory, item.name))), {
    headers: {"Content-Length": String(item.size)},
  });
};
env.APPROVED_RELEASES = JSON.stringify({latest: pin});
assert.equal((await request("/latest/" + name)).status, 502);
console.log("Unchanged nonpublishable rehearsal rejected", pin.sha256);
// Simulate an approved pin entirely in memory. No change to either candidate.
receipt.qualification.publishable = true;
bytes = Buffer.from(JSON.stringify(receipt));
pin.sha256 = hash(bytes);
for (const slot of ["latest", "previous"]) {
  env.APPROVED_RELEASES = JSON.stringify({[slot]: pin});
  const index = await (await request("/")).text();
  assert.doesNotMatch(index, /flex|owner-|github|engineering-provenance/i);
  for (const asset of [...assets, {name, size: bytes.length, digest: "sha256:" + pin.sha256}]) {
    const path = "/" + slot + "/" + asset.name;
    assert.ok(index.includes('href="' + path + '"'));
    const response = await request(path);
    assert.equal(response.status, 200, path);
    assert.equal(response.headers.get("Location"), null);
    const digest = createHash("sha256");
    let length = 0;
    for await (const chunk of response.body) {
      digest.update(chunk);
      length += chunk.length;
    }
    assert.equal(length, asset.size);
    assert.equal("sha256:" + digest.digest("hex"), asset.digest);
    console.log(slot, asset.name, length, asset.digest);
  }
  const other = slot === "latest" ? "previous" : "latest";
  assert.equal((await request("/" + other + "/" + name)).status, 404);
  assert.equal((await request("/" + slot + "/SentriFaceEdgeFlex-" + pin.version + "-x64.exe")).status, 404);
}
env.DOWNLOADS_ENABLED = "false";
assert.equal((await request("/previous/" + name)).status, 404);
console.log("Both local slots, complete byte comparison and disable PASS");
