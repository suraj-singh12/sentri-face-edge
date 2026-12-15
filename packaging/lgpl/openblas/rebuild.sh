#!/bin/bash -e
# Rebuild the libopenblas64_ DLL from the corresponding-source companion.
#
# Runs the producer's own script (MacPython/openblas-libs 1949e84a, tools/build_openblas.sh)
# on the release tarballs in the companion. The only changes are the ones a tarball
# needs: the script's git commands are removed and the library name that
# "git describe" printed for OpenBLAS c2f4bdbb is supplied as a constant.
#
# Run from the Rtools 4.0 shell (C:\rtools40\usr\bin\bash.exe -l) on Windows x64:
#   SRC=/c/path/to/companion/sources OUT=/c/path/to/output bash rebuild.sh
: "${SRC:?set SRC to the companion sources directory}"
: "${OUT:?set OUT to an output directory}"
WORK="${WORK:-$OUT/work}"
rm -rf "$WORK"; mkdir -p "$WORK/openblas-libs" "$OUT"
tar -xf "$SRC/openblas-libs-1949e84a.tar.gz" -C "$WORK/openblas-libs" --strip-components=1
rm -rf "$WORK/openblas-libs/OpenBLAS"; mkdir -p "$WORK/openblas-libs/OpenBLAS"
tar -xf "$SRC/OpenBLAS-c2f4bdbb.tar.gz" -C "$WORK/openblas-libs/OpenBLAS" --strip-components=1

cd "$WORK/openblas-libs"
sed -e '/^git submodule update/d' -e '/^git fetch origin/d' -e '/^git clean -fxd/d' -e '/^git reset --hard/d' \
    -e 's|^OPENBLAS_VERSION=.*|OPENBLAS_VERSION=v0.3.23-293-gc2f4bdbb|' \
    tools/build_openblas.sh > tools/build_openblas_from_tarball.sh
! grep -n '^git \|$(git ' tools/build_openblas_from_tarball.sh

# Same environment as the producer's workflow (.github/workflows/windows.yml, 64-bit ILP64 job).
unset OPENBLAS_COMMIT
export PATH="/ucrt64/bin:$PATH"
export MSYSTEM=UCRT64 BUILD_BITS=64 PLAT=x86_64 INTERFACE64=1
export LDFLAGS="-lucrt -static -static-libgcc"
export START_DIR="$(cygpath -w "$PWD")"
export OPENBLAS_ROOT="$(cygpath -w "$WORK/opt")"
gcc --version | head -1 | tee "$OUT/toolchain.txt"
bash tools/build_openblas_from_tarball.sh

cp -v "$WORK/opt/64/bin/"libopenblas64_*.dll "$OUT/"
(cd "$OUT" && sha256sum libopenblas64_*.dll | tee libopenblas64_.dll.sha256)
