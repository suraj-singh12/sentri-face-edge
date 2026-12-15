#!/bin/bash
set -ex
# Rebuild opencv_videoio_ffmpeg*_64.dll from the corresponding-source companion.
#
# This is the Windows x64 half of opencv_3rdparty d63d7c1 ffmpeg/make_mingw.sh and
# ffmpeg/build_videoio_plugin.sh, with the same configure options, reading the release
# tarballs in the companion instead of cloning. The i686 half is omitted because the
# 32-bit DLL is not distributed.
#
# Mounts: /src (companion "sources" directory, read-only), /recipe (this directory),
#         /out (receives the rebuilt DLL). Everything is compiled under /build.
SRC=/src
UPSTREAM=${SRC}/opencv-ffmpeg-build-d63d7c1/ffmpeg
BUILD_DIR=/build
CPU_COUNT=$(nproc || echo 4)
mkdir -p ${BUILD_DIR} /app
cp -r ${UPSTREAM}/. /app/
cd /app
CURRENT_DIR=/app

unpack() { mkdir -p "$2"; tar -xf "$1" -C "$2" --strip-components=1; }
unpack ${SRC}/ffmpeg-4.4.5.tar.xz ${BUILD_DIR}/ffmpeg
unpack ${SRC}/libvpx-v1.15.0.tar.gz ${BUILD_DIR}/libvpx
unpack ${SRC}/libaom-3.11.0.tar.gz ${BUILD_DIR}/aom
unpack ${SRC}/opencv-09892c9.tar.gz ${BUILD_DIR}/opencv
mkdir -p ${BUILD_DIR}/openh264
cp -r ${SRC}/openh264-v1.8.0-api/. ${BUILD_DIR}/openh264/

## libvpx
libvpx_x64_DIR=${BUILD_DIR}/libvpx_x64
libvpx_configure_OPTIONS="--disable-examples --disable-unit-tests --disable-install-bins --disable-docs --disable-shared --enable-static --enable-vp8 --enable-vp9 --disable-multithread"
(
  mkdir -p ${libvpx_x64_DIR}
  rsync -a ${BUILD_DIR}/libvpx/ ${libvpx_x64_DIR}
  cd ${libvpx_x64_DIR}
  CROSS=x86_64-w64-mingw32- ./configure --target=x86_64-win64-gcc ${libvpx_configure_OPTIONS} --prefix=${libvpx_x64_DIR}/install
  make -j ${CPU_COUNT}
  make install
)

## OpenH264 run-time loading wrapper (API headers only; no OpenH264 code is linked)
openh264_DIR=${BUILD_DIR}/openh264
openh264_x86_64_DIR=${openh264_DIR}/install_x86_64
(
  mkdir -p ${openh264_x86_64_DIR}/include/wels ${openh264_x86_64_DIR}/lib/pkgconfig
  install -m 644 ${openh264_DIR}/codec/api/svc/codec*.h ${openh264_x86_64_DIR}/include/wels
  x86_64-w64-mingw32-gcc -m64 -O2 -I${CURRENT_DIR}/openh264_wrapper -I${openh264_x86_64_DIR} \
    -c ${CURRENT_DIR}/openh264_wrapper/wels/openh264_wrapper.c -o ${openh264_x86_64_DIR}/lib/openh264_wrapper.o
  x86_64-w64-mingw32-ar rcs ${openh264_x86_64_DIR}/lib/libopenh264_wrapper.a ${openh264_x86_64_DIR}/lib/openh264_wrapper.o
  cat >${openh264_x86_64_DIR}/lib/pkgconfig/openh264.pc << EOF
prefix=${openh264_x86_64_DIR}
includedir=\${prefix}/include

Name: OpenH264
Description: OpenH264 wrapper with dynamic loading
Version: 1.8
Libs: -L\${prefix}/lib -lopenh264_wrapper
Libs.private:
Cflags: -I${CURRENT_DIR}/openh264_wrapper -I\${prefix} -I\${includedir}
EOF
)

## libaom
AOM_DIR=${BUILD_DIR}/aom
AOM_X64_DIR=${BUILD_DIR}/aom_x64
AOM_CONFIGURE_OPTIONS="-DENABLE_TESTS=OFF -DENABLE_EXAMPLES=OFF -DENABLE_TOOLS=OFF -DENABLE_DOCS=OFF -DCONFIG_MULTITHREAD=1 -DCONFIG_AV1_ENCODER=1"
(
  mkdir -p "${AOM_X64_DIR}"
  cd "${AOM_X64_DIR}"
  cmake -GNinja -DAOM_TARGET_CPU=generic -DCMAKE_TOOLCHAIN_FILE=${AOM_DIR}/build/cmake/toolchains/x86_64-mingw-gcc.cmake -DCMAKE_INSTALL_PREFIX=${AOM_X64_DIR}/install ${AOM_CONFIGURE_OPTIONS} ${AOM_DIR}
  cmake --build . --target install
)

## FFmpeg
FFMPEG_x86_64_DIR=${BUILD_DIR}/ffmpeg_x86_64
FFMPEG_CONFIGURE_OPTIONS="--pkg-config=pkg-config --enable-static --enable-avresample --enable-w32threads --enable-libopenh264 --enable-libvpx --disable-filters --disable-bsfs --disable-programs --disable-debug --disable-cuda --disable-cuvid --disable-nvenc --enable-libaom"
(
  mkdir -p ${FFMPEG_x86_64_DIR}
  rsync -a ${BUILD_DIR}/ffmpeg/ ${FFMPEG_x86_64_DIR}
  cd ${FFMPEG_x86_64_DIR}
  PKG_CONFIG_PATH=${openh264_x86_64_DIR}/lib/pkgconfig:${libvpx_x64_DIR}/install/lib/pkgconfig:${AOM_X64_DIR}/install/lib/pkgconfig ./configure --enable-cross-compile --arch=x86_64 --target-os=mingw32 --cross-prefix=x86_64-w64-mingw32- ${FFMPEG_CONFIGURE_OPTIONS} --prefix=`pwd`/install
  make -j${CPU_COUNT} install
)

## OpenCV videoio plugin (upstream script, x64 tasks only)
: > ${BUILD_DIR}/env.sh
# The upstream script reuses its first argument as both build directory and task list,
# so the x64 task selection is applied to a copy instead of passed as an argument.
sed -e 's|^BUILD_DIR=.*|BUILD_DIR=/build|' \
    -e 's|^DEFAULT_TASKS=.*|DEFAULT_TASKS="build_opencv_64 build_plugin_64"|' \
    build_videoio_plugin.sh > build_videoio_plugin_x64.sh
grep -q '^DEFAULT_TASKS="build_opencv_64 build_plugin_64"$' build_videoio_plugin_x64.sh
bash -e ./build_videoio_plugin_x64.sh

mkdir -p /out
cp -v /app/opencv_videoio_ffmpeg_64.dll /out/
sha256sum /out/opencv_videoio_ffmpeg_64.dll | tee /out/opencv_videoio_ffmpeg_64.dll.sha256
x86_64-w64-mingw32-gcc --version | head -1 | tee /out/toolchain.txt
