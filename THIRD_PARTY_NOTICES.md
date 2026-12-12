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

## LGPL-2.1+ Dynamically Linked Native Libraries (Source Access and Replacement)

The standalone Windows x64 distribution may include dynamically linked or
dynamically loaded libraries governed by the GNU Lesser General Public License
Version 2.1 or later (LGPL-2.1+), specifically:

- **FFmpeg video I/O plugin (`opencv_videoio_ffmpeg*.dll`)** distributed with `opencv-python-headless` (built from FFmpeg under LGPL-2.1+).
- **GCC / MinGW runtime libraries (such as `libquadmath*.dll`)** if bundled with the `numpy` / OpenBLAS Windows wheel (governed by LGPL-2.1+ and the GCC Runtime Library Exception).

In compliance with LGPL-2.1 Sections 4 and 6:

1. **Corresponding Source Code:** The corresponding source code for these LGPL
   libraries is available from their upstream projects (FFmpeg / OpenCV-Python /
   NumPy-OpenBLAS / GCC) and will also be provided by SentriFace upon written
   request for the exact distributed version for at least three (3) years from
   the date of distribution, at no charge beyond the reasonable cost of physical
   source distribution.
2. **Library Replacement and Debugging:** Recipients may replace any dynamically
   loaded LGPL shared library (`.dll`) in the installation directory with a
   binary-compatible modified version. To the extent required by LGPL-2.1
   Section 6, modification and reverse engineering strictly for debugging
   modifications to those LGPL libraries is permitted, notwithstanding any
   general reverse-engineering restriction in SentriFace's proprietary `LICENSE`.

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
