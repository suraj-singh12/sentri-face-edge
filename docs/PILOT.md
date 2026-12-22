# SentriFace Edge for Windows

## Release notes

**3.2.0 · unsigned Windows x64 pilot pending qualification.** Windows may show an unknown publisher or SmartScreen warning. Check the source and SHA-256 before opening Setup. Stop if the file differs or Windows policy blocks it. Contact support for help.

The upgrade from 3.1.0 is unverified. Existing configurable libraries require the privately supplied Flex edition. Contact your supplier before upgrading and keep the original recognition files separately from your Safety Copy.

You can select nested photo folders without enabling Windows long paths for internal uploads. When a reference is usable but unclear, check the warning and choose a sharper photo if possible. You still confirm each reference yourself.

The unsigned Windows x64 Commercial 3.1.0 prerelease was published privately. This historical installer is ineligible for customer download slots. Check [availability and known limitations](RELEASES.md#310) before planning an installation.

Version 3.1.0 adds model setup by usage rights, verification of the original model space for older libraries and clearer recovery guidance. The installer contains no model weights. This pilot uses linear search. Start-up time can vary. The pilot offers no performance, gallery size or broad model compatibility guarantee. Migration between embedding spaces is outside this release.

In Settings, open **System details → Face recognition** to check whether earlier files are retained. **Use previous model files** is available only if those files pass verification and are compatible with the library. The recognizer must accept 112 × 112 face crops on both fixed and dynamic input axes.

## Windows editions in development

The following guidance applies to future paired releases. Check the [release index](RELEASES.md) for availability.

| Installation | Edition to use | What to keep |
| --- | --- | --- |
| New library with one fixed configuration | SentriFace Edge | Both original recognition files, matching settings and the usage details you confirmed |
| Earlier configurable pilot or an administrator who needs to change files | SentriFace Edge Flex, supplied by the owner | Current and earlier files, settings and licence records |
| Repair, reinstall or restore | The original edition | Your verified Safety Copy, separate recovery kit and code, plus the recognition materials above |

Both editions share a Windows installation location. Check the edition and version in Installed apps before upgrading. If Setup asks for the original edition, close it and contact your supplier. Keep the installation and library intact.

**Edge setup.** Check the files, usage rights and matching settings before confirming. You can retry until activation succeeds. After that, System details shows readiness. If recognition pauses, open **Repair face recognition** and supply the original contents. Renaming a file is fine. Different files or settings will fail verification. Restoring an older copy preserves the protection already on this library.

**Flex setup.** An administrator can change files from System details. Verify compatibility and confirm the change. Returning to the previous files requires a retained, verified pair compatible with the saved library.

For support, use **About & support** or [support@sentriface.in](mailto:support@sentriface.in). Include the edition, version, last successful step and the displayed message. Keep photographs, recognition files, licence keys and recovery codes private.

For the unreleased interface, see the [combined file selection and confirmation steps](../models/MODELS.md#local-setup) and [masked recovery entries](../models/MODELS.md#library-model-identity). The steps below describe the published pilot.

## Before you install

You need an x64 Windows computer, administrator permission for Setup, Windows Firewall enabled, a [licence for this computer](LICENSING.md#offline-activation) and [two compatible local model files](../models/MODELS.md#local-setup). Setup requires Windows build 17763 or later. The minimum build check alone does not establish support for every Windows edition.

## Before you upgrade

Finish pending work. Make and verify an external Safety Copy. Record its time and the last saved change. Keep the recovery kit and protect the code separately. Retain both original models, licensing evidence, SHA-256 values, calibration and independent records linking the model space and embedding inventory to the library. A Safety Copy excludes the model files.

## Verify the installer

Obtain the installer, checksums, notices and corresponding source together from the approved supplier. Only the default edition is intended for [customer downloads](https://downloads.sentriface.in). The command below uses the historical private pilot filename. Check the [publisher](LICENSING.md) and release details. In PowerShell, use the exact filename for the approved version.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\SentriFaceEdge-3.1.0-Commercial-x64.exe'
```

Compare the entire digest with the installer line in `SHA256SUMS.txt`. Stop on a mismatch. A checksum verifies the bytes against that list. This pilot has no Authenticode signature.

## Install or upgrade

1. Close SentriFace Edge. For an upgrade, use the same Windows account and installation location. Preserve the data directory and install over the existing version.
2. Run Setup, review the EULA and follow the prompts. Keep Windows Firewall enabled. Launch the installed application, create the first administrator on a new installation or sign in with the existing account. Complete licence activation when prompted. Check licence and offline enforcement in System details.
3. Before saving faces, select local, authorized SCRFD-compatible ONNX detector and 512-dimensional ArcFace-compatible ONNX recognizer files. Declare the permitted use and check the pair before confirming activation. The Commercial software licence grants no rights to third-party weights. A research declaration permits only the declared research use.
4. Once embeddings exist, the original detector, recognizer and embedding space are required. Keep the processing settings. Equal vector lengths or filenames alone cannot establish compatibility. For older data follow [original model verification](../models/MODELS.md#library-model-identity). Stop if the evidence is missing. Never guess fingerprints.
5. Check People and Events against known records. Review recognition suggestions and explicitly confirm each face before finalizing an Encounter. Check that the saved participants and media match your decisions.

## Review photographs

Click anywhere in the **Check a photo** drop area to choose one image. In **Review photos**, use **Choose a folder** for a directory and its subfolders, or **Choose photos** to select individual images. Check the grouping before continuing.

**Skip for now** keeps the photograph in the Event. Resolve each skipped face before finishing. **Discard selected** excludes only the selected faces. To remove an entire photograph during Faces, open **More review actions → Discard photo**, select its number, check the preview and confirm. This removes its draft decisions and sighting notes. Review affected Relations again. Keep at least one photograph with a detected face or use **Discard Event** to abandon the draft.

You can import discarded photographs again. A photo retained in a finalized Event remains excluded from new imports.

## Recover a library

Select the intended backup by date and source. A verified managed copy can be an empty pre-restore snapshot. Verification confirms that a copy can be restored. Check the expected people and latest covered work before deleting any other copy. Keep newer work separately before restoring. A restore returns the library to the selected point.

Use Backups & restore for managed backups. If recognition is paused, an administrator can use **Restore from a backup…**. For a fresh installation, recover the key before creating a library. Use the PowerShell command below with the kit path on your drive and a private local file containing just the recovery code on one line. Delete the code file after startup. Create a temporary administrator if prompted, import the matching encrypted copy with the recovery code and restore it.

```powershell
Start-Process "$env:ProgramFiles\SentriFace Edge\SentriFaceEdge.exe" -ArgumentList '--recover-kit "R:\SentriFace Backup\sentriface-recovery-kit.json"' -RedirectStandardInput code.txt
```

Restart and sign in with the restored account. Supply the original model files separately and verify their identity. Check the last covered note, people, events and linked photographs. If any check fails, preserve the copies and contact your SentriFace supplier without sharing biometric records, licence keys or recovery codes.

For a damaged installation use the same approved installer to repair it. Setup refuses an in-place downgrade. For an unsuccessful change on the 3.1.0 pilot or Flex, **Use previous model files…** is available in System details only when the previous files are retained and usable. Keep the original library binding. Before uninstalling, verify your external recovery materials.

[Software licensing and third-party rights](LICENSING.md) · [Model requirements](../models/MODELS.md)
