const repo = "suraj-singh12/sentriface-edge-installers";
const installer = "SentriFaceEdge-3.2.0-x64.exe";
const names = [installer, installer + ".sha256", installer + ".provenance.json",
  "SentriFaceEdge-3.2.0-LGPL-Corresponding-Source-Windows-x64.zip",
  "lgpl-corresponding-source-manifest.json", "compliance-manifest.json",
  "dependency-inventory.json", "THIRD_PARTY_NOTICES.md", "EULA.txt", "RELEASE-NOTES.md", "SHA256SUMS.txt"];
const size = 9 * 1024 * 1024;

async function hash(body) {
  return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", body)),
    byte => byte.toString(16).padStart(2, "0")).join("");
}

export default {
  async fetch(request) {
    const path = new URL(request.url).pathname;
    if (path === "/repos/" + repo) return Response.json({private: true, full_name: repo});
    const bytes = new Uint8Array(size);
    const digest = await hash(bytes);
    const manifest = JSON.stringify({
      contract: "sentriface.release-manifest", contract_version: 1, product: "edge", version: "3.2.0",
      tag: "v3.2.0", edition: "commercial", qualification: {publishable: true},
      assets: names.map(name => ({name, size_bytes: size, sha256: digest})),
    });
    const pin = await hash(new TextEncoder().encode(manifest));
    if (path === "/pin") return Response.json({version: "3.2.0", sha256: pin});
    if (path.endsWith("/tags/v3.2.0")) return Response.json({
      tag_name: "v3.2.0", draft: false, prerelease: true,
      assets: [{id: 1, name: "release-manifest.json", state: "uploaded", size: manifest.length, digest: "sha256:" + pin},
        ...names.map((name, i) => ({id: i + 2, name, size, state: "uploaded", digest: "sha256:" + digest}))],
    });
    if (path.endsWith("/assets/1")) return new Response(manifest);
    if (!path.endsWith("/assets/2")) return new Response(null, {status: 404});
    if (request.headers.get("authorization") === "Bearer corrupt") bytes[0] = 1;
    return new Response(bytes);
  }
};
