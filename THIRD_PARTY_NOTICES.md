# Third-Party Notices

SentriFace Edge incorporates third-party Python, native, and JavaScript
components. Each third-party component remains governed by its own upstream
license. SentriFace's proprietary `LICENSE` notice does not replace, supersede,
or restrict those upstream licenses, nor does it substitute for a separate
commercial End-User License Agreement (EULA) or written customer contract.

## Model Weights (BYOM Commercial Policy)

Face detector and recognizer weights are not included in Commercial
distributions and are never downloaded by SentriFace. Operators must supply
compatible ONNX weights, retain model provenance and license records, and
confirm that their commercial and redistribution rights cover the intended
deployment. Checksum verification protects installation integrity; it does not
create or grant model rights.

For non-commercial research use, the operator must instead declare and comply
with the applicable model terms. SentriFace records but does not authenticate
any commercial or non-commercial research assertion. A declaration and checksum
verification do not create or grant model rights.

## Python Runtime and Bundled Python / Native Dependencies

The standalone Windows x64 application bundles the CPython 3.12 runtime and
pinned packages from `requirements-release.lock` (exact per-release versions and
licenses are recorded in `dependency-inventory.json`):

- **CPython 3.12 Runtime** — Python Software Foundation License Version 2 (PSF-2.0).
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

1. **Corresponding Source Code (Companion Distribution Gate — No Unsupported
   Written Offer):** This notice does **not** make an unsupported three-year
   written-offer commitment on the distributor's behalf. Before any external
   commercial distribution of the installer, the distributor must either (a)
   accompany the installer on the same download page or distribution medium
   with the exact-version corresponding source archives matching the pinned
   wheel versions and DLL hashes recorded in
   `third_party_licenses/LGPL_SOURCE_AND_REPLACEMENT.md` (LGPL-2.1
   Section 6(a)/(d)), or (b) remove/replace those LGPL DLLs prior to release.
2. **Library Replacement and Debugging:** Recipients may replace any listed
   dynamically loaded LGPL shared library (`.dll`) in the installation
   directory (`{app}\cv2\opencv_videoio_ffmpeg*.dll` or
   `{app}\numpy.libs\libopenblas64_*.dll`) with a binary-compatible modified
   version without relinking `SentriFaceEdge.exe`. To the extent required by
   LGPL-2.1 Section 6, modification and reverse engineering strictly for
   debugging modifications to those LGPL libraries is permitted,
   notwithstanding any general reverse-engineering restriction in SentriFace's
   proprietary `LICENSE`.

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
