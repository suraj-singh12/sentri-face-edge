import worker from "./downloads.mjs";
export default {
  async test() {
    const latest = await (await fetch("https://fixture/pin")).json();
    for (const token of ["valid", "corrupt"]) {
      const response = await worker.fetch(new Request("https://downloads.sentriface.in/latest/SentriFaceEdge-3.2.0-x64.exe"),
        {GITHUB_TOKEN: token, DOWNLOADS_ENABLED: "true", APPROVED_RELEASES: JSON.stringify({latest})});
      if (response.status !== 200) throw Error("unexpected status " + response.status);
      let bytes;
      try {
        bytes = await response.arrayBuffer();
      } catch (error) {
        if (token === "valid") throw error;
        console.log("corrupt stream aborted");
        continue;
      }
      if (token === "corrupt" || bytes.byteLength !== 9 * 1024 * 1024) throw Error("incorrect transfer");
      console.log("valid transfer", bytes.byteLength);
    }
  }
};
