# Issue #122 final r4 corrections review package

- **Archive:** `qa-evidence/final-corrections-bundles/SentriFace-Edge-Final-Corrections-Review.zip`. It was committed once and removed in the next commit; the ZIP commit is named in `FINAL-CORRECTIONS-STATE.md` and on PR #120.
- **Size and checksum:** 74,366,443 bytes, SHA-256 `65d83815a5930bc29616dc997d25edadd2d782ba7c694b675d02af3d1b7edaa0`. The 159 files inside are listed in its `SHA256SUMS`.
- **Code candidate:** `3ba2dec`.
- **Video:** `SentriFace-Edge-Final-Corrections.mp4`, 05:25, 48 chapters, frozen r4 on the left and the running application on the right.

To retrieve it:

```bash
git show <zip-commit>:qa-evidence/final-corrections-bundles/SentriFace-Edge-Final-Corrections-Review.zip > SentriFace-Edge-Final-Corrections-Review.zip
sha256sum SentriFace-Edge-Final-Corrections-Review.zip   # 65d83815…daa0
unzip SentriFace-Edge-Final-Corrections-Review.zip -d review && (cd review && sha256sum -c SHA256SUMS)
```

The package contains:

- the A1–A9 disposition ledger and index, with one paired frame per item;
- paired PNGs at 1440 light, 1440 dark and 390 compact, plus before states;
- the A8 real-model admission evidence;
- the A3 empty-queue findings;
- the remaining deviations and owner decisions;
- local test results;
- the recording tools.

The accepted Stage A and Pass 2 package (`qa-evidence/FINISHING-REVIEW.md`, 18:03 master video) is unchanged.
