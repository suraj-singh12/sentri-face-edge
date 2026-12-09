# Issue #6 finishing review

The review ZIP contains one chaptered master comparison video (18:03, 179 chapters; frozen r4 left, running application right), SS01–SS35 dispositions with master timestamps and paired final PNGs, the chapter and operation-coverage indexes, the recorder's paired captures, recording tools, local verification logs and file checksums. The archive lives at an immutable commit. [Download the finishing review ZIP](https://raw.githubusercontent.com/suraj-singh12/sentri-face-edge/c232bfccc8e8e7713a10442358393e82db493a3e/qa-evidence/finishing-bundles/SentriFace-Edge-Finishing-Review.zip)

SHA-256 `a695fb109c467ac70f5c683b70617255866b35e041e4c2128e4924c6a643d27b` (79,982,409 bytes, 155 checksummed files). Run `sha256sum -c SHA256SUMS` inside the unpacked archive.

Stage A is `d3d45e3`; Pass 2 is `7e89a06`, `9c18c79` and `8af969a`; `175446e` fixes the merge dialog actions that hosted CI found clipped at 900×700. Nineteen recording groups ran at `8af969a` and the `management` group at `175446e`; the two differ only in the merge dialog. Later commits change recording tools and evidence records only. The archive is retained in commit history and excluded from the current production tree. It replaces the first archive at `5445d86` (SHA-256 `7858c0c0342cc411e40c65b89bb51e956710d2f39a4a52a496ee63d0f7850a91`), which predates the fix.

The owner's 35 screenshots were unavailable (HTTP 404), so dispositions follow the written findings, frozen r4 and reproduced product states. Native Windows qualification, screen readers, production models and entitlements, the #115 integration and independent acceptance remain open. [PR #120 checks](https://github.com/suraj-singh12/sentri-face-edge/pull/120/checks)
