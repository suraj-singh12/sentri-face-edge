# Runtime comparison addendum

Both packaged runtime pairs have byte-identical counterparts on the controlled guest. The 3.0.0 release matches the Windows system directory. The engineering installer matches Visual Studio 2022 Build Tools VC Redist 14.44.35112 x64 Microsoft.VC143.CRT. These matches identify available copies. They do not establish which path the hosted compiler used.

| Module | Reference 14.52.37029.0 SHA-256 | Engineering 14.44.35211.0 SHA-256 |
| --- | --- | --- |
| msvcp140.dll | 59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685 | 0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9 |
| msvcp140_1.dll | 1c6522f4d005539109aa040f063659704bfda94a224142f50942573cfbcf7ec9 | bfad5aef4c63a669e3c140655cdfdf395b6c979b400a447bd5dcb65ed8826c3d |

Reproduce by comparing the two entries in the published release manifest and local Commercial payload with the installed module records in the P11 and Q31 block environment captures, then hashing the available counterparts. The approval register cites 14.44.35211.0. Confirm distribution authority for the actual selected pair and verify the compiler environment before commissioning corrected bytes. Keep the original payloads intact. A runtime match alone cannot restore failed sentinel eligibility.

The installer copies the distribution recursively over existing files. The 3.0.0 source tree includes index-DoDpX1ty.js. The other residual filename has unverified origin. The strict inventory check is defined for a clean installation. Preserve the upgrade observation separately and compare pre/post inventories for any corrected upgrade. The inspected 3.1.0 build excludes hnswlib and qhnswlib via Nuitka. The installed linear fallback cannot qualify native HNSW execution.
