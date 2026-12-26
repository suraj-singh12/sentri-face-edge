# Third-Party Notices

SentriFace Edge incorporates third-party Python, native, and JavaScript
components. Each third-party component remains governed by its own upstream
license. The proprietary notice in `LICENSE` and the Commercial agreement in
`EULA.txt` preserve those component licenses and the rights they grant.

## Model Weights

Commercial is software-only BYOM. The Commercial installer excludes face
detector and recognizer weights, and the offline application does not download
them. Operators must obtain compatible ONNX weights and retain provenance and
license records covering their intended use and any transfer they undertake.

The separate Research edition is for personal, non-commercial use by
Suraj Singh only, subject to the applicable model permissions.
InsightFace's [v0.7 model
terms](https://github.com/deepinsight/insightface/blob/v0.7/python-package/README.md#license)
limit its published pretrained weights to non-commercial research. The terms
for InsightFace source code are separate. No model rights are granted by
SentriFace. Onboarding declarations record the operator's assertion and
checksums identify model bytes.

## Python Runtime and Bundled Python / Native Dependencies

The standalone Windows x64 application bundles the CPython 3.12 runtime and
pinned packages from `requirements-release.lock` (exact per-release versions and
licenses are recorded in `dependency-inventory.json`):

- **CPython 3.12 Runtime** — Python Software Foundation License Version 2 (PSF-2.0) and included historical and third-party notices.
- **SQLCipher Community Edition** (Zetetic LLC) — Open-source BSD-style license.
- **`sqlcipher3`** — MIT License.
- **`argon2-cffi` and `argon2-cffi-bindings`** — MIT License (bundled PHC Argon2 reference implementation under CC0-1.0 / Apache-2.0).
- **`cffi` and `pycparser`** — MIT License / BSD-3-Clause License.
- **`colorama`** — BSD-3-Clause License.
- **`cryptography`** — Dual-licensed under Apache-2.0 OR BSD-3-Clause (includes bundled OpenSSL / Rust cryptographic primitives under their respective licenses).
- **`flatbuffers`** — Apache-2.0 License.
- **`keyring`** (and `jaraco.classes`, `jaraco.context`, `jaraco.functools`, `more-itertools`, `pywin32-ctypes`) — MIT License / BSD-3-Clause License.
- **`loguru` and `win32-setctime`** — MIT License.
- **`numpy`** — BSD-3-Clause License. Windows wheels bundle OpenBLAS (BSD-3-Clause), LAPACK (BSD-3-Clause), and MinGW/GCC runtime libraries (see LGPL notice below).
- **`onnxruntime`** — MIT License (Copyright Microsoft Corporation; includes third-party notices for Eigen, Abseil, SafeInt, and related components).
- **`opencv-python-headless`** — MIT License (wrapper); OpenCV library under Apache-2.0 License. Unused OpenCV Haar cascade XML files (`cv2/data/haarcascade_*.xml`) are excluded from SentriFace distributions. Includes dynamically loaded FFmpeg video I/O plugin (`opencv_videoio_ffmpeg*.dll`; see LGPL notice below).
- **`packaging`** — Apache-2.0 OR BSD-2-Clause License.
- **`protobuf`** — BSD-3-Clause License.
- **`PyNaCl` and bundled `libsodium`** — Apache-2.0 License / ISC License.
- **Microsoft Visual C++ runtime** — Microsoft redistributable code
  (`msvcp140.dll`, `msvcp140_1.dll`, `vcruntime140.dll`, and
  `vcruntime140_1.dll`). Shipped unchanged with the application subject to the
  [Visual Studio 2022 redistribution terms](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution).

## Inventory vs. Redistribution Compliance

`dependency-inventory.json` records the build-time package inventory (Python
and frontend lockfile closure). An inventory alone is **not** redistribution
compliance. Every installed Windows distribution also ships the complete
verbatim upstream license texts, copyright notices, and third-party notice
files under `third_party_licenses/` alongside this file, together with:

- `third_party_licenses/compliance-manifest.json` — machine-readable mapping of
  every installed package, collected verbatim license file (with SHA-256),
  detected LGPL native DLLs, and unresolved pre-distribution obligations.
- `third_party_licenses/python/CPython-LICENSE.txt` — full PSF-2.0 text for
  the bundled CPython 3.12 runtime.
- `third_party_licenses/python/<package>-<version>/` and
  `third_party_licenses/frontend/<package>-<version>/` — verbatim upstream
  `LICENSE`, `COPYING`, and `ThirdPartyNotices` files from the exact built
  wheels and npm packages (with canonical texts in `third_party_licenses/supplemental/`
  for packages whose binary wheel/tarball omits a standalone license file and
  for statically linked SQLCipher Community Edition).
- `third_party_licenses/tooling/InnoSetup-license.txt` — exact verbatim Inno
  Setup 7.1.1 license text.
- `third_party_licenses/LGPL_SOURCE_AND_REPLACEMENT.md` — exact-version LGPL
  DLL hashes, library-replacement procedure, and pre-distribution source
  accompaniment requirement.

## LGPL-2.1+ Dynamically Linked Native Libraries (Source Access and Replacement)

The standalone Windows x64 distribution includes dynamically loaded native
libraries governed in whole or in part by the GNU Lesser General Public License
Version 2.1 or later (LGPL-2.1+):

- **FFmpeg video I/O plugin (`cv2\opencv_videoio_ffmpeg*.dll`)** distributed
  with `opencv-python-headless` (FFmpeg under LGPL-2.1+; full LGPL-2.1/LGPL-3.0
  and third-party texts installed in
  `third_party_licenses/python/opencv-python-headless-*/LICENSE-3RD-PARTY.txt`).
- **OpenBLAS / GCC runtime (`numpy.libs\libopenblas64_*.dll`)** distributed
  with `numpy` (OpenBLAS and LAPACK under BSD-3-Clause; statically linked
  `libgfortran` under GPL-3.0-with-GCC-exception and `libquadmath` under
  LGPL-2.1-or-later; full texts installed in
  `third_party_licenses/python/numpy-*/LICENSE.txt`).

In compliance with LGPL-2.1 Sections 4 and 6:

1. **Corresponding source.** When SentriFace distributes an installer
   containing these binaries, it provides equivalent access to the matching
   corresponding-source companion alongside the installer. The installed
   `third_party_licenses/LGPL_SOURCE_AND_REPLACEMENT.md` identifies the DLLs
   and their SHA-256 hashes. The companion contains the matching sources,
   build recipes and replacement instructions.
2. **Library replacement and debugging.** You may modify the LGPL components
   for your own use and replace the affected shared DLLs
   (`{app}\cv2\opencv_videoio_ffmpeg*.dll` and
   `{app}\numpy.libs\libopenblas64_*.dll`) with compatible rebuilt binaries
   without relinking `SentriFaceEdge.exe`. You may reverse engineer the
   combined work to debug those modifications as permitted by the LGPL.

## Bundled Frontend Runtime Dependencies

The compiled browser UI (`sentriface/ui_static`) bundles JavaScript runtime
packages locked in `frontend/package-lock.json` (exact per-release versions and
licenses are recorded in `dependency-inventory.json`), all under permissive
open-source licenses:

- **React and React DOM (`react`, `react-dom`, `scheduler`)** — MIT License (Meta Platforms, Inc.).
- **Mantine UI (`@mantine/core`, `@mantine/hooks`, `@mantine/notifications`, `@mantine/store`)** — MIT License.
- **Tabler Icons (`@tabler/icons`, `@tabler/icons-react`)** — MIT License.
- **Floating UI (`@floating-ui/core`, `@floating-ui/dom`, `@floating-ui/react`, `@floating-ui/react-dom`, `@floating-ui/utils`)** — MIT License.
- **TweetNaCl (`tweetnacl`)** — Unlicense (public domain).
- **Supporting UI runtime helpers** (`@babel/runtime`, `clsx`, `csstype`, `detect-node-es`, `dom-helpers`, `get-nonce`, `js-tokens`, `loose-envify`, `object-assign`, `prop-types`, `react-is`, `react-number-format`, `react-remove-scroll`, `react-remove-scroll-bar`, `react-style-singleton`, `tabbable`, `tagged-tag`, `use-callback-ref`, `use-sidecar`) — MIT License; `react-transition-group` — BSD-3-Clause License; `tslib` — 0BSD License; `type-fest` — MIT OR CC0-1.0.

## Experimental Desktop Package Only (Electron Runtime, Unreleased)

The unsigned experimental installers "SentriFace Edge Desktop (Experimental)"
and "SentriFace Edge Flex Desktop (Experimental)" ([#236](https://github.com/suraj-singh12/sentri-face-edge/issues/236)
W3) additionally redistribute the Electron runtime. The browser-mode installer
does not contain any of it. Exact versions, download URLs and SHA-256 hashes
are pinned in `desktop/runtime.json` and recorded per build in
`desktop-build-manifest.json`.

- **Electron 45.8.2** (`SentriFaceEdgeDesktop.exe` and its runtime files) — MIT
  License, Copyright (c) Electron contributors and GitHub Inc. Installed as
  `licenses/desktop-runtime/LICENSE`.
- **Chromium 156.0.8078.159, V8 15.6.75.113 and Node.js 24.24.0**, as built into
  Electron — BSD-3-Clause (Chromium, V8), MIT (Node.js) and the many component
  licences listed in Electron's `LICENSES.chromium.html`, installed verbatim as
  `licenses/desktop-runtime/LICENSES.chromium.html`.
- **FFmpeg (`ffmpeg.dll`)** — LGPL-2.1-or-later. The package ships Electron's
  separate FFmpeg build for the same release (`ffmpeg-v45.8.2-win32-x64.zip`,
  built with `proprietary_codecs=false`), not the default `ffmpeg.dll`, so it
  contains no H.264, H.265 or AAC decoders. SentriFace plays no audio or video.
  Source: Chromium 156.0.8078.159 `third_party/ffmpeg` as used by Electron
  v45.8.2. The library is loaded dynamically and can be replaced in the
  installation folder; `licenses/desktop-runtime/FFMPEG.txt` gives the hashes,
  source reference and replacement instructions. A downloadable
  corresponding-source companion for this DLL is not yet produced; that is an
  open item before any distribution beyond engineering evaluation.

The experimental package is built with these tools, which are never shipped:
`@electron/asar` 4.3.4 and `@electron/fuses` 2.1.3 (MIT) and `resedit` 3.1.1
(MIT), locked in `desktop/packaging/package-lock.json`. No legal clearance of
the Electron redistribution is claimed here; see
`docs/desktop/PACKAGING.md#redistribution-inventory`.

## Build Tooling and Installer Stub Notices

- **Inno Setup 7** (Copyright Jordan Russell & Martijn Laan) — Used to compile
  the Windows x64 installer and setup stub. Inno Setup is distributed under the
  Inno Setup License (a modified zlib-style open-source license), which permits
  commercial distribution of generated installers without royalty and does not
  restrict the license of the packaged application. JR Software's official
  purchase FAQ (`https://jrsoftware.org/inno-setup/purchase`) notes that
  purchasing a commercial license is requested to support development but is not
  legally required to use or distribute installers commercially.
- **Nuitka** — Apache-2.0 License (used at build time to compile Python modules;
  generated standalone binaries are not subject to copyleft).

## Notice Retention

Installer and source distributions must retain this `THIRD_PARTY_NOTICES.md`
file and `LICENSE` alongside the distributed software.
