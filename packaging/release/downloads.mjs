// Cloudflare module. Only the owner-approved manifest pins select customer releases.
const repository = "suraj-singh12/sentriface-edge-installers";
const api = "https://api.github.com/repos/" + repository;
const origin = "https://downloads.sentriface.in";
const reference = {
  version: "3.0.0",
  sha256: "c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b",
};

async function sha256(bytes) {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return hex(digest);
}

function hex(digest) {
  return Array.from(digest, b => b.toString(16).padStart(2, "0")).join("");
}

// Keep the last chunk until the Worker has checked the full upstream stream.
// A mismatch aborts the transfer even when GitHub reports the expected length.
function verifiedBody(body, asset) {
  const stream = new crypto.DigestStream("SHA-256");
  const writer = stream.getWriter();
  let received = 0;
  let last;
  return body.pipeThrough(new TransformStream({
    async transform(chunk, controller) {
      received += chunk.byteLength;
      if (received > asset.size) throw Error();
      await writer.write(chunk);
      if (last) controller.enqueue(last);
      last = chunk;
    },
    async flush(controller) {
      await writer.close();
      const digest = hex(new Uint8Array(await stream.digest));
      if (received !== asset.size || "sha256:" + digest !== asset.digest) throw Error();
      controller.enqueue(last);
    },
  }));
}

async function github(path, token, binary = false) {
  const response = await fetch(api + path, {
    redirect: "manual",
    headers: {
      Authorization: "Bearer " + token,
      Accept: binary ? "application/octet-stream" : "application/vnd.github+json",
      "User-Agent": "SentriFace-Downloads",
    },
  });
  if (binary && response.status === 302) {
    const location = new URL(response.headers.get("Location"));
    if (location.origin !== "https://release-assets.githubusercontent.com" ||
        location.username || location.password || location.hash) throw Error();
    // Start a fresh request without credentials. Never forward the signed URL.
    return fetch(location, { redirect: "error" });
  }
  if (response.status !== 200) throw Error();
  return response;
}

function filenames(pin, probe = false) {
  if (typeof pin.version !== "string" || !/^\d+\.\d+\.\d+$/.test(pin.version) ||
      !/^[a-f0-9]{64}$/.test(pin.sha256)) throw Error();
  if (probe ? pin.version !== reference.version || pin.sha256 !== reference.sha256
            : [reference.version, "3.1.0"].includes(pin.version)) throw Error();
  const suffix = probe ? "-Commercial-x64.exe" : "-x64.exe";
  const installer = "SentriFaceEdge-" + pin.version + suffix;
  return [
    installer, installer + ".sha256", installer + ".provenance.json",
    "SentriFaceEdge-" + pin.version + "-LGPL-Corresponding-Source-Windows-x64.zip",
    "lgpl-corresponding-source-manifest.json", "compliance-manifest.json",
    "dependency-inventory.json", "THIRD_PARTY_NOTICES.md", "EULA.txt",
    "RELEASE-NOTES.md", "SHA256SUMS.txt", "release-manifest.json",
  ];
}

function index(pins) {
  const sections = [];
  for (const slot of ["latest", "previous"]) {
    const pin = pins[slot];
    if (!pin) continue;
    const links = filenames(pin).map(name =>
      `<li><a href="/${slot}/${name}">${name}</a></li>`).join("");
    sections.push(`<h2>${slot} · ${pin.version}</h2><ul>${links}</ul>`);
  }
  if (!sections.length) return new Response(null, { status: 404 });
  return new Response(`<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>SentriFace Edge downloads</title>
    <style>body{max-width:48rem;margin:3rem auto;padding:0 1rem;font:1rem/1.7 system-ui;overflow-wrap:anywhere}h2{text-transform:capitalize}</style>
    <h1>SentriFace Edge downloads</h1>
    <p>Unsigned Commercial prereleases for Windows x64. Bring your own licensed models.</p>
    ${sections.join("")}</html>`, {
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" },
  });
}

function privateMetadata(value) {
  return /edge[ -]?flex|\bflex\b|sentriface-edge-installers|owner-[0-9]+[.]|engineering-provenance|suraj-singh12|sentri-face-edge/i.test(JSON.stringify(value));
}

async function download(pin, filename, token, probe = false) {
  if (!token) throw Error();
  if (!filenames(pin, probe).includes(filename)) return new Response(null, { status: 404 });
  const tag = "v" + pin.version;
  const info = await (await github("", token)).json();
  if (info.full_name !== repository || info.private !== true || info.archived || info.disabled) throw Error();
  const release = await (await github("/releases/tags/" + tag, token)).json();
  if (release.draft !== false || release.prerelease !== true || release.tag_name !== tag) throw Error();
  const assets = new Map(release.assets.map(asset => [asset.name, asset]));
  if (!probe) {
    const names = filenames(pin);
    if (assets.size !== names.length || !names.every(name => assets.has(name))) throw Error();
  }
  const manifest = assets.get("release-manifest.json");
  if (assets.size !== release.assets.length || manifest.state !== "uploaded" ||
      manifest.digest !== "sha256:" + pin.sha256 || manifest.size > 2 ** 20) throw Error();
  const receipt = await github("/releases/assets/" + manifest.id, token, true);
  if (receipt.status !== 200) throw Error();
  const bytes = await receipt.arrayBuffer();
  if (bytes.byteLength !== manifest.size || await sha256(bytes) !== pin.sha256) throw Error();
  const data = JSON.parse(new TextDecoder().decode(bytes));
  if (!probe && (data.product !== "edge" || privateMetadata(data))) throw Error();
  if (data.contract !== "sentriface.release-manifest" || data.contract_version !== 1 ||
      data.edition !== "commercial" || data.version !== pin.version || data.tag !== tag ||
      data.qualification?.publishable !== true || data.assets.length + 1 !== assets.size) throw Error();
  const approved = new Set([manifest.name]);
  for (const item of data.assets) {
    const asset = assets.get(item.name);
    if (!/^[a-f0-9]{64}$/.test(item.sha256) || !Number.isSafeInteger(item.size_bytes) ||
        item.size_bytes <= 0 || approved.has(item.name) || asset.state !== "uploaded" || asset.size !== item.size_bytes ||
        asset.digest !== "sha256:" + item.sha256) throw Error();
    approved.add(item.name);
  }
  if (!approved.has(filename)) return new Response(null, { status: 404 });
  const asset = assets.get(filename);
  let body = bytes;
  if (asset !== manifest) {
    const response = await github("/releases/assets/" + asset.id, token, true);
    if (response.status !== 200) throw Error();
    const binary = filename.endsWith(".exe") || filename.endsWith(".zip");
    if (binary && asset.size > 8 * 1024 * 1024) {
      const length = response.headers.get("Content-Length");
      if (!response.body || (length !== null && Number(length) !== asset.size)) throw Error();
      body = verifiedBody(response.body, asset);
    } else {
      if (asset.size > 8 * 1024 * 1024) throw Error();
      body = await response.arrayBuffer();
      if (body.byteLength !== asset.size || "sha256:" + await sha256(body) !== asset.digest) throw Error();
      if (!binary) {
        const text = new TextDecoder("utf-8", { fatal: true }).decode(body);
        if (privateMetadata(filename.endsWith(".json") ? JSON.parse(text) : text)) throw Error();
      }
    }
  }
  return new Response(body, { headers: {
    "Content-Type": "application/octet-stream",
    "Content-Disposition": 'attachment; filename="' + filename + '"',
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  } });
}

// Reserve a short window before any GitHub calls, including failed attempts.
// Cache only a marker per Cloudflare location, never a verification result.
let nextVerification = 0;
async function verifyChecksum(token) {
  if (!token) throw Error();
  const now = Date.now();
  const busy = () => new Response(null, {
    status: 429, headers: { "Retry-After": "60", "Cache-Control": "no-store" },
  });
  if (now < nextVerification) return busy();
  nextVerification = now + 60000;
  const key = origin + "/internal/checksum-window";
  const cache = globalThis.caches?.default;
  if (cache) {
    if (await cache.match(key)) return busy();
    await cache.put(key, new Response("busy", { headers: { "Cache-Control": "public, max-age=60" } }));
  }
  const response = await download(reference, "SHA256SUMS.txt", token, true);
  const bytes = await response.arrayBuffer();
  const digest = await sha256(bytes);
  if (bytes.byteLength !== 1006 ||
      digest !== "2e41c42fcfab3f79d0c5b860e774aadd89acef22192c690954d46aa94f91a154") throw Error();
  return Response.json({ verified: true, version: reference.version, sha256: digest },
    { headers: { "Cache-Control": "no-store" } });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = /^\/(latest|previous)\/([a-zA-Z0-9_-][a-zA-Z0-9._-]*)$/.exec(url.pathname);
    if (url.origin !== origin || url.username || url.password || url.hash || url.search || request.method !== "GET") {
      return new Response(null, { status: 404 });
    }
    try {
      if (env.DOWNLOADS_ENABLED !== "true") {
        if (url.pathname === "/") return new Response("SentriFace Downloads — Coming soon.");
        if (url.pathname === "/verify-checksum") return await verifyChecksum(env.GITHUB_TOKEN);
        return new Response(null, { status: 404 });
      }
      const pins = JSON.parse(env.APPROVED_RELEASES || "{}");
      if (url.pathname === "/") return index(pins);
      if (!match) return new Response(null, { status: 404 });
      const pin = pins[match[1]];
      if (!pin) return new Response(null, { status: 404 });
      return await download(pin, match[2], env.GITHUB_TOKEN);
    } catch {
      return new Response(null, { status: 502 });
    }
  },
};
