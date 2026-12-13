# Build environment for the OpenCV FFmpeg videoio plugin (Windows x64, MinGW-w64 cross build).
# Package set is identical to opencv_3rdparty d63d7c1 ffmpeg/docker/Dockerfile; xz-utils is
# added only to unpack the release tarballs shipped in the corresponding-source companion.
FROM ubuntu:20.04

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      build-essential pkg-config software-properties-common curl git rsync xz-utils \
      cmake texinfo yasm bison m4 flex pax ninja-build \
      mingw-w64 g++-mingw-w64-x86-64 nasm && \
    rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash", "/recipe/rebuild.sh"]
