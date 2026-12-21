import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";
import worker from "../packaging/release/downloads.mjs";

const hash = text => createHash("sha256").update(text).digest("hex");
const repo = { full_name: "suraj-singh12/sentriface-edge-installers", private: true };
const api = "https://api.github.com/repos/" + repo.full_name;
const origin = "https://downloads.sentriface.in";

function fixture(version, product = "edge") {
  const installer = "SentriFaceEdge-" + version + "-x64.exe";
  const names = ["SHA256SUMS.txt", installer, installer + ".sha256", installer + ".provenance.json",
    "SentriFaceEdge-" + version + "-LGPL-Corresponding-Source-Windows-x64.zip",
    "lgpl-corresponding-source-manifest.json", "compliance-manifest.json",
    "dependency-inventory.json", "THIRD_PARTY_NOTICES.md", "EULA.txt", "RELEASE-NOTES.md"];
  const manifest = JSON.stringify({
    contract: "sentriface.release-manifest", contract_version: 1, version, tag: "v" + version,
    qualification: { publishable: true }, edition: "commercial",
    product, assets: names.map(name => ({ name, size_bytes: version.length, sha256: hash(version) })),
  });
  const release = {
    draft: false, prerelease: true, tag_name: "v" + version,
    assets: [manifest, ...names.map(() => version)].map((body, index) => ({
      id: index + 1, name: index ? names[index - 1] : "release-manifest.json",
      state: "uploaded", digest: "sha256:" + hash(body), size: body.length,
    })),
  };
  return { manifest, release, pin: { version, sha256: hash(manifest) } };
}

test("verification mode withholds both slots even with valid release pins", async t => {
  const { pin } = fixture("3.0.0");
  const env = { GITHUB_TOKEN: "fixture", APPROVED_RELEASES: JSON.stringify({ latest: pin, previous: pin }) };
  const upstream = t.mock.method(globalThis, "fetch", async () => Response.json(repo));
  assert.match(await (await worker.fetch(new Request(origin), env)).text(), /Coming soon/);
  for (const path of ["/latest/SHA256SUMS.txt", "/previous/SHA256SUMS.txt",
    "/latest/SentriFaceEdge-3.0.0-Commercial-x64.exe", "/verify-checksum?file=x", "/verify-checksum/x"]) {
    assert.equal((await worker.fetch(new Request(origin + path), env)).status, 404);
  }
  const url = origin + "/verify-checksum";
  assert.equal((await worker.fetch(new Request(url, { method: "POST" }), env)).status, 404);
  assert.equal((await worker.fetch(new Request(url), {})).status, 502);
  assert.equal(upstream.mock.callCount(), 0);
  let marker;
  const cache = {
    async match() { return marker; },
    async put(key, response) {
      assert.equal(key, origin + "/internal/checksum-window");
      marker = response;
    },
  };
  globalThis.caches = { default: cache };
  t.after(() => { delete globalThis.caches; });
  const response = await worker.fetch(new Request(url), env);
  assert.equal(response.status, 502);
  assert.equal(await response.text(), "");
  assert.equal(upstream.mock.calls[1].arguments[0], api + "/releases/tags/v3.0.0");
  assert.equal(marker.headers.get("Cache-Control"), "public, max-age=60");
  const retry = await worker.fetch(new Request(url), env);
  assert.equal(retry.status, 429);
  assert.equal(retry.headers.get("Retry-After"), "60");
  const fresh = await import("../packaging/release/downloads.mjs?fresh");
  assert.equal((await fresh.default.fetch(new Request(url), env)).status, 429);
  assert.equal(upstream.mock.callCount(), 2);
});

for (const [slot, version] of [["latest", "3.2.0"], ["previous", "3.0.1"]]) {
  test(slot + " streams only the approved prerelease through the branded URL", async t => {
    const { manifest, release, pin } = fixture(version);
    const env = { DOWNLOADS_ENABLED: "true", APPROVED_RELEASES: JSON.stringify({ [slot]: pin }), GITHUB_TOKEN: "fixture" };
    const request = name => worker.fetch(new Request("https://downloads.sentriface.in/" + slot + "/" + name), env);
    const location = "https://release-assets.githubusercontent.com/fixture";
    const upstream = t.mock.method(globalThis, "fetch", async (url, options) => {
      if (String(url) === location) {
        assert.equal(options.headers, undefined);
        return new Response(version);
      }
      assert.equal(options.redirect, "manual");
      assert.equal(options.headers.Authorization, "Bearer fixture");
      if (url === api) return Response.json(repo);
      if (url === api + "/releases/tags/v" + version) return Response.json(release);
      if (url.endsWith("/assets/1")) return new Response(manifest);
      assert.ok(url.endsWith("/assets/2"));
      return Response.redirect(location, 302);
    });
    const page = await (await worker.fetch(new Request(origin), env)).text();
    assert.ok(page.includes(`href="/${slot}/SentriFaceEdge-${version}-x64.exe"`));
    assert.ok(page.includes(`href="/${slot}/SentriFaceEdge-${version}-LGPL-Corresponding-Source-Windows-x64.zip"`));
    assert.ok(!page.includes(slot === "latest" ? "/previous/" : "/latest/"));
    assert.equal((await worker.fetch(new Request(origin + "/verify-checksum"), env)).status, 404);
    assert.equal(upstream.mock.callCount(), 0);
    assert.equal(await (await request("release-manifest.json")).text(), manifest);
    const response = await request("SHA256SUMS.txt");
    assert.equal(await response.text(), version);
    assert.equal(response.headers.get("Location"), null);
    const before = upstream.mock.callCount();
    assert.equal((await request("engineering-provenance.json")).status, 404);
    assert.equal((await request("SentriFaceEdge-9.9.9-Commercial-x64.exe")).status, 404);
    for (const path of ["SentriFaceEdgeFlex-3.1.0-x64.exe", "SentriFaceEdge%46lex-3.1.0-x64.exe",
      "%53HA256SUMS.txt", "other/SHA256SUMS.txt", "SHA256SUMS.txt?owner=1", "SHA256SUMS.txt/"]) {
      assert.equal((await request(path)).status, 404);
    }
    assert.doesNotMatch(page, /flex|github|installers/i);
    assert.equal(upstream.mock.callCount(), before);
    const last = release.assets.pop();
    assert.equal((await request("SHA256SUMS.txt")).status, 502);
    release.assets.push({ ...last, name: "SentriFaceEdgeFlex-3.1.0-x64.exe" });
    assert.equal((await request("release-manifest.json")).status, 502);
    release.assets[release.assets.length - 1] = last;
    release.draft = true;
    assert.equal((await request("SHA256SUMS.txt")).status, 502);
    release.draft = false;
    release.assets[1].digest = "sha256:" + hash("changed");
    assert.equal((await request("SHA256SUMS.txt")).status, 502);
    release.assets[1].digest = "sha256:" + hash(version);
    pin.sha256 = hash("unapproved");
    env.APPROVED_RELEASES = JSON.stringify({ [slot]: pin });
    assert.equal((await request("SHA256SUMS.txt")).status, 502);
  });
}

test("withhold wrong products, unsafe redirects, corrupt receipts and disabled slots", async t => {
  let cut = fixture("3.1.1", "flex");
  let location = "https://example.org/asset";
  const request = (path = "/latest/SHA256SUMS.txt") => worker.fetch(new Request(origin + path), {
    DOWNLOADS_ENABLED: "true", APPROVED_RELEASES: JSON.stringify({ latest: cut.pin }), GITHUB_TOKEN: "fixture",
  });
  t.mock.method(globalThis, "fetch", async url => {
    if (url === api) return Response.json(repo);
    if (url.includes("/tags/")) return Response.json(cut.release);
    if (url.endsWith("/assets/1")) return new Response(cut.manifest);
    if (url.endsWith("/assets/2")) return location ? Response.redirect(location, 302) : new Response("wrong");
    throw Error();
  });
  assert.equal((await request("/previous/SHA256SUMS.txt")).status, 404);
  assert.equal((await request("/latest/release-manifest.json")).status, 502);
  cut = fixture("3.1.1");
  assert.equal((await request()).status, 502);
  location = null;
  assert.equal((await request()).status, 502);
  cut = fixture("3.1.0");
  assert.equal((await request()).status, 502);
  cut = fixture("3.0.0");
  assert.equal((await request()).status, 502);
});

test("historical checksum reference cannot become a customer pin", async t => {
  const reference = {
    version: "3.0.0",
    sha256: "c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b",
  };
  const upstream = t.mock.method(globalThis, "fetch", async () => Response.json(repo));
  for (const pin of [reference, fixture("3.1.0").pin]) {
    const env = { DOWNLOADS_ENABLED: "true", GITHUB_TOKEN: "fixture",
      APPROVED_RELEASES: JSON.stringify({ latest: pin, previous: pin }) };
    for (const path of ["/", "/latest/SHA256SUMS.txt", "/previous/release-manifest.json"]) {
      assert.equal((await worker.fetch(new Request(origin + path), env)).status, 502);
    }
  }
  assert.equal(upstream.mock.callCount(), 0);
});

test("even a pinned Edge manifest must exclude private metadata and match installer bytes", async t => {
  const cut = fixture("3.2.0");
  const installer = cut.release.assets[2];
  let body = "wrong";
  t.mock.method(globalThis, "fetch", async url => {
    if (url === api) return Response.json(repo);
    if (url.endsWith("/tags/v3.2.0")) return Response.json(cut.release);
    if (url.endsWith("/assets/1")) return new Response(cut.manifest);
    assert.ok(url.endsWith("/assets/" + installer.id));
    return new Response(body);
  });
  const request = () => worker.fetch(new Request(origin + "/latest/" + installer.name), {
    DOWNLOADS_ENABLED: "true", GITHUB_TOKEN: "fixture", APPROVED_RELEASES: JSON.stringify({ latest: cut.pin }),
  });
  assert.equal((await request()).status, 502);
  body = cut.pin.version;
  assert.equal(await (await request()).text(), body);
  for (const privateValue of ["flex", "owner-3.2.0", "engineering-provenance.json"]) {
    cut.manifest = JSON.stringify({ ...JSON.parse(cut.manifest), archive: privateValue });
    cut.pin.sha256 = hash(cut.manifest);
    Object.assign(cut.release.assets[0], { digest: "sha256:" + cut.pin.sha256, size: cut.manifest.length });
    assert.equal((await request()).status, 502);
  }
});

test("large downloads abort on corrupt or truncated upstream bytes", async t => {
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
  t.after(() => { delete crypto.DigestStream; });
  const cut = fixture("3.2.0");
  const installer = cut.release.assets[2];
  const bytes = new Uint8Array(9 * 1024 * 1024);
  const data = JSON.parse(cut.manifest);
  Object.assign(data.assets[1], { size_bytes: bytes.length, sha256: hash(bytes) });
  Object.assign(installer, { size: bytes.length, digest: "sha256:" + hash(bytes) });
  cut.manifest = JSON.stringify(data);
  cut.pin.sha256 = hash(cut.manifest);
  Object.assign(cut.release.assets[0], { digest: "sha256:" + cut.pin.sha256, size: cut.manifest.length });
  let length = bytes.length;
  t.mock.method(globalThis, "fetch", async url => {
    if (url === api) return Response.json(repo);
    if (url.endsWith("/tags/v3.2.0")) return Response.json(cut.release);
    if (url.endsWith("/assets/1")) return new Response(cut.manifest);
    assert.ok(url.endsWith("/assets/" + installer.id));
    return new Response(bytes.subarray(0, length), { headers: { "Content-Length": String(installer.size) } });
  });
  const read = async () => {
    const response = await worker.fetch(new Request(origin + "/latest/" + installer.name), {
      DOWNLOADS_ENABLED: "true", GITHUB_TOKEN: "fixture", APPROVED_RELEASES: JSON.stringify({ latest: cut.pin }),
    });
    assert.equal(response.status, 200);
    return response.arrayBuffer();
  };
  assert.equal(hash(new Uint8Array(await read())), data.assets[1].sha256);
  bytes[0] = 42;
  await assert.rejects(read());
  length--;
  await assert.rejects(read());
});
