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
  return Array.from(digest, b => b.toString(16).padStart(2, "0")).join("");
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
    if (location.origin !== "https://release-assets.githubusercontent.com") throw Error();
    // Start a fresh request without credentials. Never forward the signed URL.
    return fetch(location, { redirect: "error" });
  }
  if (response.status !== 200) throw Error();
  return response;
}

async function download(pin, filename, token) {
  if (!token || !/^\d+\.\d+\.\d+$/.test(pin.version) || !/^[a-f0-9]{64}$/.test(pin.sha256)) throw Error();
  // Reject unknown paths before spending any authenticated API requests.
  const installer = "SentriFaceEdge-" + pin.version + "-Commercial-x64.exe";
  const allowed = [
    installer, installer + ".sha256", installer + ".provenance.json",
    "SentriFaceEdge-" + pin.version + "-LGPL-Corresponding-Source-Windows-x64.zip",
    "lgpl-corresponding-source-manifest.json", "compliance-manifest.json",
    "dependency-inventory.json", "THIRD_PARTY_NOTICES.md", "EULA.txt",
    "RELEASE-NOTES.md", "SHA256SUMS.txt", "release-manifest.json",
  ];
  if (!allowed.includes(filename)) return new Response(null, { status: 404 });
  const tag = "v" + pin.version;
  const info = await (await github("", token)).json();
  if (info.full_name !== repository || info.private !== true || info.archived || info.disabled) throw Error();
  const release = await (await github("/releases/tags/" + tag, token)).json();
  if (release.draft !== false || release.prerelease !== true || release.tag_name !== tag) throw Error();
  const assets = new Map(release.assets.map(asset => [asset.name, asset]));
  const manifest = assets.get("release-manifest.json");
  if (assets.size !== release.assets.length || manifest.state !== "uploaded" ||
      manifest.digest !== "sha256:" + pin.sha256 || manifest.size > 2 ** 20) throw Error();
  const receipt = await github("/releases/assets/" + manifest.id, token, true);
  if (receipt.status !== 200) throw Error();
  const bytes = await receipt.arrayBuffer();
  if (bytes.byteLength !== manifest.size || await sha256(bytes) !== pin.sha256) throw Error();
  const data = JSON.parse(new TextDecoder().decode(bytes));
  if (data.contract !== "sentriface.release-manifest" || data.contract_version !== 1 ||
      data.edition !== "commercial" || data.version !== pin.version || data.tag !== tag ||
      data.qualification?.publishable !== true || data.assets.length + 1 !== assets.size) throw Error();
  const approved = new Set([manifest.name]);
  for (const item of data.assets) {
    const asset = assets.get(item.name);
    if (approved.has(item.name) || asset.state !== "uploaded" || asset.size !== item.size_bytes ||
        asset.digest !== "sha256:" + item.sha256) throw Error();
    approved.add(item.name);
  }
  if (!approved.has(filename)) return new Response(null, { status: 404 });
  const asset = assets.get(filename);
  let body = bytes;
  if (asset !== manifest) {
    const response = await github("/releases/assets/" + asset.id, token, true);
    if (response.status !== 200) throw Error();
    body = response.body;
  }
  return new Response(body, { headers: {
    "Content-Type": "application/octet-stream",
    "Content-Disposition": 'attachment; filename="' + filename + '"',
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  } });
}

async function verifyChecksum(token) {
  const response = await download(reference, "SHA256SUMS.txt", token);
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
    if (url.origin !== origin || url.search || request.method !== "GET") {
      return new Response(null, { status: 404 });
    }
    try {
      if (url.pathname === "/") return new Response("SentriFace Downloads — Coming soon.");
      if (env.DOWNLOADS_ENABLED !== "true") {
        if (url.pathname === "/verify-checksum") return await verifyChecksum(env.GITHUB_TOKEN);
        return new Response(null, { status: 404 });
      }
      if (!match) return new Response(null, { status: 404 });
      const pin = JSON.parse(env.APPROVED_RELEASES || "{}")[match[1]];
      if (!pin) return new Response(null, { status: 404 });
      return await download(pin, match[2], env.GITHUB_TOKEN);
    } catch {
      return new Response(null, { status: 502 });
    }
  },
};
