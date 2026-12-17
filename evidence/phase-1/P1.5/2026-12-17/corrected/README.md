# P1.5 corrected checkpoint · 17 December 2026 · HOLD

Server 2022 build 20348, unsigned Commercial development only. Base dev 3c5f521664fdd1db2ffc3bba73785528b6564de8, engineering 78ecd635e4588c0003733cf96063221d3cdde922, tree 75f61295cc87b3e68cac451669bd15579932dea7. Only src/sentriface/_version.py changed to 3.1.0 in detached b77a18f1407c9967f6441b3f63482ab3135f2da2, tree 69a99cf35e33c32f18c2f20a3b51d5cd13b73e37.

|Input|Git blob|
|---|---|
|Version|779686743c33c63ae905b6dd315d9feab07e7b34|
|Build script|9a1fb3bfdc75f8abc2c8c331c01d7e470cba23d7|
|Release lock|2b8aaa60f9e71df388c6eaf56f73fe9a2ca48f06|
|Frontend lock|f1a04b577ec724dd97d6753152c6efe3f3c678c6|

Reproduction parameters in the provisioned Windows shell (controlled test weights, Python 3.12, Inno 7, isolated install). Original command transcript unavailable.

    .\build_release.ps1 -DevelopmentBuild -InstallerVariants Commercial -RecordPayload -ReferenceRuntimeDirectory C:\sfe-qual\crt17\System64

Cached MSI and cabinet validated with Microsoft Corporation signatures. Signed 14.52.37029.0 MSVCP files matched the reference. [Loaded SHA-256 pairs](modules.json) after inference match for all eleven dependencies. Formal runtime verification remains separate. Two loopback test aborts before packaging (WinError 10053), then one installer after sending the request in one write. 1,691 passed, 253 skipped, 175 subtests and 263 frontend passes.

|Output|SHA-256|
|---|---|
|Installer|95526714a8a98ff2ec46863d5b8af8a60296db3e568a23f63165051ba764990e|
|Executable|822731045a6a6a3b24a40035a83cafdd57419ff5d0ea1940e781852438aaca65|
|Checkpoint manifest|278731e1dea6cffabffb8dbab20e809afbac57ba30919b5c13c76b009be52157|
|Staged Commercial manifest|a6e49da53e49b7c3f8488697dc67903f7dd2ee9cf339983a4c4e986429c45392|
|LGPL source, 217295049 bytes|c31da18a2b9f1a026494072cd71e72d7d7a6a10dbba135058e5906f2d0467d80|

## Installed observations

- Upgrade 0, repair 0, downgrade refused 1, uninstall 0, reinstall 0. Final upgrade after replay 0. All 148 payload entries matched, no old bundles. Privacy checks passed on installed files and 12 staged assets including notices, EULA, metadata, UI and manifests. Private engineering provenance retained. Model-free.
- Unbound library paused. Verified binding resumed recognition. 3,212 deterministic checks passed including 3,072 components. Fixed-time World, relationship choices, People lifecycle, roles, nine threshold cases and data continuity passed. Compatible activation and rollback passed. Damaged previous and malformed model/calibration refused 422. Damaged active setup blocked launch, restored bytes reopened.
- Synthetic constant recognizer a7c802421d1d6a78c5f9802df705c256ee02225c975992d3f01306e86794e0dd returned 409 model_library_incompatible with original space intact. Real second-space qualification remains open.
- Disposable MBR IFS/exFAT Safety Copy clone dismounted. Tampering and wrong code refused. Authentic import, restore, restart and login passed. Immediate reinstall encountered 409. After lineage comparison, binding and activation succeeded and inference returned one face. Strict proof byte equality still fails on both versions. Directory identity and selected entry metadata change on restored copies. Authenticated targets match sealed digests.
- Firewall profiles and outbound block verified. Sampled loopback TCP only, no UDP or external browser requests. Authenticated 1440×900 People, Events, World, Settings and System details, keyboard Find and Escape, zero unnamed buttons on corrected screens and zero browser errors. [Reference](refui-trace.json) and [candidate](corrected-trace.json) are single traces in ms. Repeated UI timing, full visual and final documentation acceptance remain open.
- Final checks verified 4,655 private and 432 delta pins, 7,592 historical files, 1,262 P1.5 entries, 3,358 dependencies and 22 helpers, original operator inventory and sealed snapshot. Private Q32 and Q32ref retain raw runs.

## Frozen gates

[Candidate](timings.json) and [same-boot 3.0.0 replay](reference.json) use three restored blocks of 45, first five excluded. See [calculation](diagnostic.py) and [paint assessment](assess.py) against [controls](../../2026-12-16/windows-reference/controls.json). Outside arrays list missed percentiles. Throughput is lower bounded. Both versions cross the same 16 of 18 limits. Only World HTTP and Find stay inside. Find and resume lack paired sentinel clearance. Reference drift blocks overall parity and attribution.

Peak retains the failed reference sentinel, irreversible at trial index 7. All 13 withheld limits remain open (six unstable controls, five drifted sentinels and two startup memory metrics). Absolute scheduling stopped at startup trial 18 with 176.6 ms gap over 150 ms ceiling. Independent cold boots require host restoration.

[Repeat script](repeat.py) and [scores](repeat.txt) extend the prior installed scripts. Supply source and isolated qhnswlib 0.8.6 directories. Seed 160, 512 dimensions, duplicate tie, six probes, k=5, M=16, construction and search ef=200 at 10k. Fixed queries agree. Default parallel rebuilds vary within one revision. One thread stabilizes rebuilds but approximation still loses neighbors. Diagnostic ef=10000 recovers all six linear top IDs. Original misses below 0.40 preserve those threshold decisions. Optional native exact parity remains unqualified. Commercial excludes both native imports and linear fallback matched through 10k. No recognition changes.

[World script](world.py) and [output](world.txt) cover 250/1000/5000/10000 with one and four participants, one fresh connection and one warm read each. Installed real-model scale, formal private write and live Worker verification remain open.
