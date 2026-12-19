# Issue #123 follow-up review package

- **Archive:** `qa-evidence/issue-122-followup/bundles/SentriFace-Edge-Issue-123-Review.zip`, committed at `d16120c015046dcddf90f63cf17435d4777251fe` and removed in the following commit.
- **Size and checksum:** 79,986,883 bytes, SHA-256 `a220f4d73e7e185aed0f5ca0bedb1c1b3909116ac3c1669c2d2560fb8498fc44`. It holds 102 files; `SHA256SUMS` lists the other 101. After publication the ZIP was downloaded again from the raw URL below: its SHA-256 matched and all 101 inner checksums passed.
- **Recorded on:** `bd84e6814c9e2e259685fadadaa80d1fd31f559d` (tree `c9af8414…`). Its application code (`src/`, `frontend/`) is that of `e3331e6`; later commits change only evidence and documentation.
- **Video:** `SentriFace-Edge-Issue-123-Whole-Application.mp4`, 27:36, 260 chapters, 26 groups, frozen r4 on the left and the running application on the right. Every group was recorded on the same commit.
- **Indexes in this checkout:** [chapters](issue-122-followup/CHAPTERS.md), [requirements](issue-122-followup/REQUIREMENTS.md), [operation coverage](issue-122-followup/OPERATION-COVERAGE.md). The ledger is [FOLLOWUP-EXECUTION-STATE.md](../docs/historical/FOLLOWUP-EXECUTION-STATE.md).

To retrieve it:

```bash
curl -L -o SentriFace-Edge-Issue-123-Review.zip \
  https://raw.githubusercontent.com/suraj-singh12/sentri-face-edge/d16120c015046dcddf90f63cf17435d4777251fe/qa-evidence/issue-122-followup/bundles/SentriFace-Edge-Issue-123-Review.zip
sha256sum SentriFace-Edge-Issue-123-Review.zip   # a220f4d7…fc44
unzip SentriFace-Edge-Issue-123-Review.zip && (cd SentriFace-Edge-Issue-123-Review && sha256sum -c SHA256SUMS)
```

The package contains the video, the chapter, requirement, operation-register, SS01–SS35 and A1–A9 indexes, one paired frame per requirement and finding, the operator's original SS1 and SS2 inputs with paired after-captures (including 1280 × 640 and dark 390 × 844), the execution ledger, the B2 measurements, the independent review, interim CI results and the recording tools.

The earlier packages (`qa-evidence/FINAL-CORRECTIONS-REVIEW.md`, `qa-evidence/FINISHING-REVIEW.md`) are unchanged and describe earlier candidates.
