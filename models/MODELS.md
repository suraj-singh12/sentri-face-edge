# Recognition model policy

Commercial SentriFace Edge distributions do not bundle or download face-recognition weights (bring-your-own-models / BYOM). The separate Research installer is reserved for `suraj-singh12`'s personal, non-commercial research in the owner-only private Research repository. Its model-permission gate is documented in [Licensing and distribution](../docs/LICENSING.md).

SentriFace sells model-independent recognition software, not model weights or model
rights. Operators supply their own detector and recognizer, choose the legal basis
for their intended use, and remain responsible for model licensing and biometric
processing. SentriFace records that assertion but does not authenticate it or grant
third-party rights.

After local account login, an ONNX installation with missing or changed model files
opens the Model Setup screen instead of the main application. The screen presents
supported combinations in two columns:

- **Research only:** InsightFace `buffalo_s` (SCRFD-500MF + MobileFaceNet),
  `buffalo_l` (SCRFD-10GF + ResNet50), and `buffalo_m` (SCRFD-2.5GF +
  ResNet50). Official downloaded pretrained weights remain non-commercial
  research-only under the supplier terms.
- **Commercial use:** commercially licensed InsightFace buffalo/antelope pairs,
  another supplier-licensed SCRFD + 512-dimensional ArcFace-compatible pair, or
  a compatible pair whose model licenses explicitly permit commercial use.

Compatibility means only that SentriFace can execute the detector/recognizer
interfaces. It is not an endorsement or a grant of model rights. In the browser,
the administrator selects local files; the server receives them through opaque,
expiring, single-use upload IDs, chooses their storage paths, and verifies their
content before creating an immutable candidate bundle. The command-line setup
flow instead requires absolute local source paths and SHA-256 values for
`detector.onnx` and `recognizer.onnx`. A custom `calibration.json` and its SHA-256
are optional; SentriFace writes hash-bound built-in thresholds when they are
omitted. Commercial declarations additionally
require the model licensor and entitlement reference; permissive declarations
require the model license name.

The API checks all four activated setup files (`detector.onnx`, `recognizer.onnx`,
`calibration.json`, and `model-usage.json`) during use. If one disappears or its
size/timestamp changes, all recognition/data endpoints fail closed and the UI
returns to Model Setup. No model download is attempted.
Install local files with SHA-256 verification:

```text
sentriface-models \
  --detector-source path/to/licensed-detector.onnx \
  --detector-sha256 <64-hex-digest> \
  --recognizer-source path/to/licensed-recognizer.onnx \
  --recognizer-sha256 <64-hex-digest> \
  --calibration-source path/to/calibration.json \
  --calibration-sha256 <64-hex-digest> \
  --usage-basis commercial-license \
  --authorized-by "Customer Administrator" \
  --organization "Customer Organization" \
  --licensor "Model Supplier" \
  --license-reference "Agreement or invoice reference" \
  --accept-model-responsibility
```

Omit both calibration options to use the generated hash-bound defaults. Supply
them together when using a custom validation calibration.

For non-commercial research only, use `--usage-basis
noncommercial-research`, `--authorized-by`, and
`--accept-model-responsibility`. System details -> Face recognition then
displays a persistent non-commercial research warning; installing or switching
to SentriFace Commercial does not convert a non-commercial research declaration
into commercial model rights. A permissively licensed model instead uses
`--usage-basis permissive-license --license-name <license>`.

The command writes `model-usage.json` beside the installed models. That local
record binds the operator's assertion to both SHA-256 hashes. SentriFace refuses
to start the ONNX runtime if the declaration is missing, incomplete, based on
older terms, or no longer matches either model.

SentriFace does not upload or authenticate license documents. False declarations
do not create model rights and may violate the SentriFace terms. Compatibility
does not imply affiliation, endorsement, or sublicensing. Replacing either model
requires a new declaration; replacing the recognizer also requires re-embedding
enrolled faces and recalibration.

The command installs `detector.onnx` and `recognizer.onnx`. Keep the supplier's
license, invoice, model card, provenance, and redistribution terms with release
records. Calibrate similarity thresholds on a representative validation dataset
for the exact installed recognizer and target false-match rate.
