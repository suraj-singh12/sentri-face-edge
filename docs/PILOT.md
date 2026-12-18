# SentriFace Edge for Windows

## Release notes

The unsigned Windows x64 Commercial 3.1.0 prerelease is in qualification. It adds model setup by usage rights, verification of the original model space for older libraries and clearer recovery guidance. The installer contains no model weights. This pilot uses linear search. Start-up time can vary. The pilot offers no performance, gallery size or broad model compatibility guarantee. Migration between embedding spaces is outside this release.

## Install or upgrade

1. Obtain the installer, checksums, notices and corresponding source from the same approved [download](https://downloads.sentriface.in). Check the installer in PowerShell with `Get-FileHash -Algorithm SHA256 -LiteralPath '.\your-installer.exe'`, substituting its actual filename. Compare the entire digest with its line in SHA256SUMS.txt. Stop on a mismatch. Check the [publisher](https://sentriface.in) and release details before running unsigned software.
2. Before upgrading, finish pending work, make a verified external Safety Copy and record its time and the last saved change. Retain the recovery kit, protect the code separately and keep both original model files, licensing evidence, SHA-256 values and calibration. Preserve independent records linking the model space and embedding inventory to the library. Close the app. Use the same Windows account and installation location.
3. Run Setup, review the EULA and follow the prompts. Keep Windows Firewall enabled. Launch the installed application, create the first administrator on a new installation or sign in with the existing account. Complete licence activation when prompted. Check licence and offline enforcement in System details.
4. Before saving faces, select local, authorized SCRFD-compatible ONNX detector and 512-dimensional ArcFace-compatible ONNX recognizer files. Declare the permitted use and check the pair before confirming activation. The Commercial software licence grants no rights to third-party weights. A research declaration permits only the declared research use.
5. Once embeddings exist, the original detector, recognizer and embedding space are required. Keep the processing settings. Equal vector lengths or filenames alone cannot establish compatibility. For older data follow [original model verification](../models/MODELS.md#library-model-identity). Stop if the evidence is missing. Never guess fingerprints.
6. Check People and Events against known records. Review recognition suggestions and explicitly confirm each face before finalizing an Encounter. Check that the saved participants and media match your decisions.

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

Restart and sign in with the restored account. Supply the original model files separately and verify their identity. Check the last covered note, people, events and linked photographs. If any check fails, preserve the copies and contact [SentriFace](https://sentriface.in) without sharing biometric records, licence keys or recovery codes.

For a damaged installation use the same approved installer to repair it. Setup refuses an in-place downgrade. For an unsuccessful model change, **Use previous model files…** is available in System details only when the previous files are retained and usable. Keep the original library binding. Before uninstalling, verify your external recovery materials.

[Software licensing and third-party rights](LICENSING.md) · [Model requirements](../models/MODELS.md)
