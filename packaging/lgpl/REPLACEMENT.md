# Rebuilding and replacing the LGPL-covered libraries

SentriFace Edge for Windows x64 installs two DLLs that contain code under the
GNU Lesser General Public License 2.1 or later. Both are separate files loaded
at run time. You may modify, rebuild and replace either one; the application
does not need to be relinked and no SentriFace licence term forbids it.

| Installed file | LGPL-covered content | Recipe |
| --- | --- | --- |
| `cv2\opencv_videoio_ffmpeg4110_64.dll` | FFmpeg 4.4.5 (statically linked, with libvpx 1.15.0, libaom 3.11.0 and a loader for a separately supplied OpenH264) | `build-recipes/ffmpeg-plugin` |
| `numpy.libs\libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0-<hash>.dll` | GCC 10.3.0 run-time libraries libquadmath (LGPL) and libgfortran (GPL with the GCC Runtime Library Exception), statically linked into OpenBLAS c2f4bdbb (BSD) | `build-recipes/openblas` |

The `sources` directory of this archive holds every input. `SHA256SUMS.txt`
lists their hashes. The compilers are not included; the recipes name the exact
ones the original builders used and where to get them.

## FFmpeg plugin

Needs Docker (any host).

```
docker build -t sfe-ffmpeg-plugin-build build-recipes/ffmpeg-plugin
docker run --rm -v "$PWD/sources:/src:ro" -v "$PWD/build-recipes/ffmpeg-plugin:/recipe:ro" -v "$PWD/out:/out" sfe-ffmpeg-plugin-build
```

Result: `out/opencv_videoio_ffmpeg_64.dll`.

## OpenBLAS

Needs Windows x64 and Rtools 4.0 (GCC and GFortran 10.3.0), listed in
`build-recipes/sources.json` with its download address and SHA-256.

```
C:\rtools40\usr\bin\bash.exe -lc "SRC=/c/companion/sources OUT=/c/companion/out bash /c/companion/build-recipes/openblas/rebuild.sh"
```

Result: `out/libopenblas64__v0.3.23-293-gc2f4bdbb-gcc_10_3_0.dll`.

## Installing a replacement

1. Close SentriFace Edge.
2. In the installation directory (by default `C:\Program Files\SentriFace Edge`), keep a copy of the original DLL.
3. Copy your DLL over the installed file, **keeping the installed file name**
   (including the `4110` in the FFmpeg plugin name and the `-<hash>` suffix in the OpenBLAS name).
4. Start SentriFace Edge.

A replacement must keep the same exported functions and calling conventions.
The rebuilt files are not byte-identical to the originals: the original
builders' timestamps and build paths are not reproducible. Reinstalling or
repairing SentriFace Edge restores the original DLLs.

SentriFace Edge does not support modified libraries, and a modified library
can change numerical or video-decoding behaviour.
