# Recognition model policy

The Commercial SentriFace Edge installer uses bring-your-own-models (BYOM)
and ships without face-recognition weights. See [private Research continuity](../docs/RELEASE_PROCESS.md#private-research-continuity)
for the status of the historical route and [Licensing and distribution](../docs/LICENSING.md)
for the terms governing local model use.

SentriFace sells model-independent recognition software, not model weights or model
rights. Operators supply their own detector and recognizer, choose the legal basis
for their intended use, and remain responsible for model licensing and biometric
processing. SentriFace records that assertion but does not authenticate it or grant
third-party rights.

For the Windows pilot, start with [installation and recovery](../docs/PILOT.md) and check [release availability](../docs/RELEASES.md). Keep the licensed files independently of backups. Saved and staged faces can prevent a model change even when Settings shows that previous files are retained.

## Windows editions in development

On Edge, successful confirmation fixes the verified file contents, calibration, usage declaration and recognition settings for that library. Cancelling or failing setup allows another attempt. Keep all originals outside the application and Safety Copy. Use the same contents for repair. A matching filename alone is insufficient.

Flex retains the administrator change and rollback procedures below. Existing compatibility checks still apply to saved and staged faces. Both editions require the same software licence and rights to the supplied files. [Windows upgrade paths](../docs/PILOT.md#windows-editions-in-development)

## Local setup

**Unreleased interface (#202 and #207).** Choose **I need help** if you don’t have both files. Use **Choose models…** to select both together, or select one and use **Add file…**. Open **Advanced options** only if you have matching settings. Select the permitted use, enter any required licence details and confirm your rights. Choose **Check files**. At **Turn on face recognition?**, confirm only when ready. Keep both originals, matching settings, licence details and independent recovery records.

The setup screen uses two server-owned `model` uploads in `model_upload_ids`. The installer accepts exactly one of the two possible assignments under the existing CPU input and output checks. It rejects duplicate content, ambiguous assignments and unsupported pairs before writing a candidate. The explicit detector and recognizer upload fields remain available to older clients. Each request uses one format. Preparation and activation still validate the chosen files and the library.

With the [edition changes](https://github.com/suraj-singh12/sentri-face-edge/pull/206), Edge fixes this choice permanently for the library. Repair needs the original files, settings and declaration. In Edge Flex an administrator can use **Change recognition files…** or, if eligible, **Use previous files…** in System details. Choose **Switch back** to confirm. Saved faces may require the original pair.

After sign-in, an ONNX installation with missing or changed files opens Model Setup.
An administrator chooses non-commercial research, a supplier licence, or a
permissive licence according to the terms that cover the intended use. Choose
an SCRFD-compatible ONNX detector and an ArcFace-compatible ONNX recognizer
with 512-dimensional embeddings. Each recognizer input height and width must be dynamic
or fixed at 112 pixels to accept the 112×112 crop.
Filenames do not select a provider or establish
compatibility. Preparation checks file identity and the runtime interface.

You can also select an existing validation calibration JSON bound to the exact
recognizer SHA-256. Without it, setup uses built-in similarity tiers of 0.40,
0.50 and 0.60. These tiers carry no validation or false-match-rate claim.
Supplier licences require the licensor and entitlement reference. Permissive
licences require the licence name. Confirm the current selection, prepare it
and then confirm activation. The previous active pair stays in use until
activation succeeds.

The server stages local uploads under opaque expiring IDs and chooses the
candidate storage paths. The CLI instead requires local paths and SHA-256 values.
The historical `scripts/fetch_models.py` entry point still runs local setup.
It does not download files.

### Library model identity

These steps apply to the 3.1.0 pilot. Choose compatible files while the library is empty. Once embeddings exist, retain the original detector, recognizer and embedding space. Earlier libraries may predate the verification screen. Before upgrading, keep a verified Safety Copy, both original model files, calibration and the records linking them to this library. If you cannot establish that link, keep recognition paused.

Each library records one embedding space in its encrypted database. The
identity covers both model SHA-256 hashes, the versioned CPU processing
pipeline, effective detector image size and confidence, recognizer crop size,
and embedding dimension. Synthetic development has a separate pipeline
identity. Similarity calibration and licensing retain their existing
authorities. A threshold change alone does not change the vector space.

New libraries bind automatically before adding embeddings. Populated libraries
may use their verified space only. Restore retains the saved binding through
the existing authenticated database snapshot. Recognition stays paused for
unknown or mismatched restored libraries. Backup and recovery still use the
same authority and keep the original rows. A compatible model may be selected
again using the normal prepare and activate workflow. Historical vector rows
are neither rewritten nor re-embedded.

**Unreleased recovery (#202).** In **Verify original files…**, choose **Check files**. Enter the verified space fingerprint in **Original file pair code** and the verified inventory fingerprint in **Library code**. Both entries are masked. Use the independent records for this library. Add the evidence reference. The app enables confirmation only when both entries match. If the records are missing, keep recognition paused.

**3.1.0 pilot.** To bind a legacy library with verified origin, keep a verified backup first
and sign in as an administrator. In **Set up face recognition**, retain the
original active bundle or choose the verified original model files and their
calibration. Choose **Verify original model files…**, then **Check file
identities**. Compare the displayed space and inventory fingerprints with the
controlled record. Enter the verified values and the evidence reference.
If the verified files were copied during setup, check and activate them
through the normal confirmation afterward. Use **Restore from a backup…**
on the same screen to return to a verified safety backup if needed.

For an authorized source installation whose offline runtime policy supports
administrative CLI access, stop SentriFace first. Use the same data directory,
original files and processing settings.

```text
sentriface --runtime onnx --data-dir LOCAL_DATA_DIR --username ADMIN --json inspect-library-model
sentriface --runtime onnx --data-dir LOCAL_DATA_DIR --username ADMIN bind-library-model --verified-space-id VERIFIED_SPACE_SHA256 --verified-inventory VERIFIED_INVENTORY_SHA256 --evidence-reference CONTROLLED_RECORD
```

Confirm that the controlled record establishes the original model hashes,
processing settings and library inventory before binding. Inspection reports
the loaded identity and inventory but supplies no historical provenance.
The binding action requires administrator access and checks the exact current
inventory again before recording evidence. Keep the hashes and
records private. An existing incompatible populated binding cannot be
overwritten. Leave genuinely unknown libraries in recovery-only use.

Local setup reports which files it wrote. Back up any existing flat calibration
and usage record before overwriting them with `--force`. Launch and verify the
effective runtime independently. The source CLI's ONNX profile and benchmark
results report the similarity tiers from the verified calibration.

The API checks all four activated setup files (`detector.onnx`, `recognizer.onnx`,
`calibration.json`, and `model-usage.json`) during use. If one disappears or its
size/timestamp changes, all recognition/data endpoints fail closed and the UI
returns to Model Setup. No model download is attempted.

At launch, verification of an already activated bundle can stop startup before
Model Setup opens. If startup reports a damaged active bundle, preserve the
library, original model files, Safety Copy and recovery kit. Contact support
before attempting repair. Keep the managed bundle intact. If only the previous
bundle fails verification, the current valid bundle can still run, but rollback
is unavailable. Settings shows whether a verified previous pair is kept
separately from whether the library allows switching to it. Saved or staged
faces prevent switching to a different embedding space.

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
requires a new declaration. For a populated library, reselect only the original pair with verified processing settings. A matching dimension does not establish
compatibility. Setup does not convert stored embeddings or certify that a
different recognizer can safely use them.

The command installs `detector.onnx` and `recognizer.onnx`. Keep the supplier's
license, invoice, model card, provenance, and redistribution terms with release
records. Calibrate similarity thresholds on a representative validation dataset
for the exact installed recognizer and target false-match rate.
