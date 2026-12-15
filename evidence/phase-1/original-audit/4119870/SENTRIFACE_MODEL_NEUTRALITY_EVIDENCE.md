# SentriFace Edge | Audit evidence and reproduction guide

**Scope** · 15 December 2026 UTC · [suraj-singh12/sentri-face-edge](https://github.com/suraj-singh12/sentri-face-edge/tree/41198707d80dd9c66609b264a49402e012b10446) · main commit `41198707d80dd9c66609b264a49402e012b10446` · root tree `55810e331e9eb449f1a481d01cbcf1cd87affa76`

Read-only review by one auditor. Findings N01–N47 are independent of keyword counts. Links use the immutable revision. Line numbers are one-based, JavaScript offsets zero-based bytes. The associated file ledger has blob IDs, file type, status, extent, linked findings, locations and follow-up per path. “Observed” means present in inspected source, byte streams or metadata. Circuits below summarize static call paths. No code path was exercised to generate a product result.

## Seven passes and falsification checks

|Pass|Method and evidence|Result and important counterexample|
|---|---|---|
|1 · Discovery|Read Git refs, traverse all blobs, verify bytes, inspect paths, decoded strings, Python AST, configuration, archives and images. See scan and concordance below.|All paths accounted for. Strongest literal classes span 76 paths, including historical files. Model names are only one way to find relevant code.|
|2 · Architecture|Start from console scripts and launchers. Follow HTTP dispatch, configuration, factories, activation, review, index, SQL, storage, licensing and restore callbacks. Check static call edges independently.|N01–18, N20, N42–47. A helper named fetch handles local paths. The server imports a distinct first-start provisioner. Plain architecture names do describe necessary technical contracts.|
|3 · Distribution|Follow all seven tracked workflow/action YAML files, local switches, recursive inputs, installed verification and private templates. Compare planning with real source commands, destination config, approval files and service metadata.|N19, N21–30, N32–35, N38–40, N43. Public dispatch is Commercial even where policy retains dual scope. Removing a single destination entry would disrupt Commercial.|
|4 · Compatibility|Compare stored quartet hashes, canonicalization, duplicate comparison, alias readers, active/previous resolution, tokens, runtime swap, vector serialization and archive format. Check synthetic encrypted fixture manifests.|N04–15, N22–24, N30, N33, N44. A timestamp-only usage change can preserve duplicate identity but change raw fingerprint. Restoring sound data does not prove recognizer compatibility.|
|5 · Exposure|Compare API status fields to React control flow and compiled literal offsets, setup and replacement, settings, profile banner, support, CLI, docs, screenshots, legal files and publication copy.|N01–03, N16–19, N31–37, N42. A missing branded string in JavaScript can still arrive through JSON. A filename can select a profile before graph validation.|
|6 · Adversarial review|Static counterexamples at each trust boundary, including benign equal-length edits, alternative encoders, missing previous state, residual media, conflicting candidates, nested content and historical execution rights. No exploit, installation or download performed.|N04, N07–13, N18, N21–30, N38–47. See challenge table. These are possible consequences or evidence gaps, not observed attacks.|
|7 · Reconciliation|Repeat remote ref read, compare unique tree paths and blob hashes, independently search exact aliases and pin literals, challenge negative conclusions, validate linked findings and file counts, check external exclusions and report consistency.|Same main returned. Linux service argument mismatch, dev targeting, effective calibration and flat CLI status found outside primary vendor terms. Whole-file semantic, installed-byte and live deployment claims remain limited.|

## Reproduction from an authorized existing checkout

These commands inspect local objects or read refs. They do not fetch weights or invoke product tooling. Run in a checkout containing the commit. Do not substitute a moving branch when reconstructing results. A later remote change warrants a separate delta review.

```sh
git ls-remote origin refs/heads/main refs/heads/dev refs/heads/v2-hardening-followups
rev=41198707d80dd9c66609b264a49402e012b10446
git rev-parse "$rev^{tree}"
git ls-tree -r -l "$rev"
git rev-list --left-right --count "$rev...7e7b4a6434b5dca23afa587d340f4d15e04fcafa"
git ls-tree -rz --name-only "$rev" | tr -cd '\000' | wc -c
git --no-optional-locks status --porcelain=v1 --untracked-files=all
git --no-optional-locks status --porcelain=v1 --ignored --untracked-files=normal
git grep -ilE 'insight[ _-]*face|deep[ _-]*insight|buffalo|antelope|w600k|det_(500m|2[.]5g|10g)|webface|scrfd|arcface|resnet' "$rev"
git grep -ilE 'urlopen|Invoke-WebRequest|Start-BitsTransfer|download|acquire|cache|provision|release[-_]payload|research|bundled-models|nuitka|iscc|recursesubdirs' "$rev"
git grep -inE 'replace_recognition_runtime|_bundle_(identity|fingerprint)|resolve_startup_model_bundle|_pack_embedding|reload_after_restore' "$rev" -- src
git grep -ilE 'embedding|recognizer|detector|profile|calibrat|model_usage|activation|sfe3|permission|rollback' "$rev"
git grep -ilE '5e4447f50245|4c06341c33c2|2_?524_?817|174_?383_?860' "$rev"
```

The first sweep classified files using Python re.I, counting each class once per file and taking the union across names and contents. This runnable equivalent reads immutable blobs. The original pass also verified working bytes against each blob's Git SHA-1, parsed JSON/JSONL and collected Python AST definitions, imports and call locations. Git SHA-1 here identifies the source object. SHA-256 is used by runtime and release authorities.

712 blobs · 29,579,097 bytes · 676 text and 36 binary by NUL heuristic · 243 Python ASTs and 119 parsed JSON or JSONL files. At least one primary class in 382 paths. Core union 76. Counts overlap.

brand 29 · family 25 · pin 9 · route 58 · contract 126 · vector 273 · supply 67

```python
import re, subprocess, collections
rev = '41198707d80dd9c66609b264a49402e012b10446'
patterns = {
    'brand': 'insight[\\W_]*face|deep[\\W_]*insight|buffalo(?:[ _-]?[sml])?|antelope(?:v2)?|webface(?:600k)?|w600k|det[_-](?:500m|2[.]5g|10g)|mobileface(?:net)?|glintr100|glint360|ms1mv|genderage\\.onnx|2d106det|1k3d68|scrfd500m',
    'family': 'scrfd|arc[ -]?face|resnet[ -]?\\d+|retinaface|sface\\b|yunet|auraface',
    'pin': '5e4447f50245|4c06341c33c2|2[_,]?524[_,]?817|174[_,]?383[_,]?860',
    'route': 'research[- _]?(?:installer|model|release|only|variant|build|payload|repository|distribution|package)|bundled[-_]models|noncommercial-research|[a-z]+[_-]research\\b|model[-_]provenance|research\\.yml',
    'contract': '\\.onnx\\b|onnxruntime|model[-_ ](?:usage|setup|activation|bundle|combination|upload|files?|weights?|licen[cs]|provision|authority|cache|dir)|calibrat(?:ion|ed)|recognizer|detector_model|SENTRIFACE_\\w*MODEL\\w*',
    'vector': 'embed(?:ding|der)|faceindex|face_index|cosine|similarity|hnsw',
    'supply': 'release[-_ ](?:pipeline|manifest|variant|payload|candidate)|upload-artifact|download-artifact|actions/cache|nuitka|ISCC|urlopen|Invoke-WebRequest|gh release|\\.zip\\b|\\.dat\\b|licenses?[-_]inventory'
}
counts = collections.Counter()
core = set()
for row in subprocess.check_output(['git','ls-tree','-rz',rev]).split(b'\0')[:-1]:
    meta, name = row.decode().split('\t',1)
    b = subprocess.check_output(['git','cat-file','blob',meta.split()[-1]])
    s = b.decode('latin1' if b'\0' in b else 'utf8', 'replace')
    for group, expr in patterns.items():
        if re.search(expr, name, re.I) or re.search(expr, s, re.I):
            counts[group] += 1
            if group in ('brand','route','pin','family'):
                core.add(name)
print(counts, len(core))
```

Further probes included binary UTF-16 LE at byte alignments zero and one, BE at zero, URL unquoting, JS-style hex and four-digit Unicode escapes, standard Base64 runs of at least 12 characters, ZIP local headers and Git LFS pointer prefix. No incremental file-class hit emerged in brand, family, pin or route from the first decoded sweep. No raw ZIP local-header or LFS pointer prefix hit. This does not prove absence of encoded material. A second pass used exact alias alternatives, Python AST string literals and URL-safe Base64 probes. Text counts include comments, code and tests. A literal scan cannot establish whether an interface is exposed or a catalogue choice is ever returned.

### Binaries and generated content

* 28 PNGs received whole-image Tesseract OCR with page segmentation mode 11. Six World mockups matched the broad contract vocabulary. For example, day-1280 shows the personal/research restriction banner. No core class appeared in the PNG OCR. OCR has false negatives and does not evaluate all visual associations.
* The tracked MP4 reported 1,110 frames at 25 fps. Twelve samples at frames 0, 100 through 1,100 were OCR-scanned with no core hit. Other frames and audio remain unreviewed. ICNS boundaries covered nine entries and ICO offsets and sizes covered seven. No claim about every constituent pixel or metadata field.
* Five issue114 synthetic .sfbackup.enc files matched documented SHA-256 values. A separate reader checked envelope lengths, used the documented synthetic fixture credential in memory, verified scrypt parameters and AES-GCM authentication with header as associated data, checked ZIP CRC, inventoried entries and read backup.json. Envelope v1, portable v3 and database v37 in all. Four archives have two entries and rich-blocked has twelve. Zero matching top-level model, calibration or recognizer keys and zero member names matching model, calibration or ONNX. No restore, DB queries or use of production credentials. This supports the source-format analysis and cannot rule out arbitrary data in media or DB columns.
* All 12 ui_static files matched a pre-existing scratch Vite output bytewise. Its build provenance and exact installer inclusion were not established. CSS, HTML, fonts if present, public files, chunks and icons were subject to the same path and raw scans. Main chunk offsets below map directly to source behavior. No build ran in this audit.

|index-DoDpX1ty.js literal or fragment|Zero-based byte starts|Origin or meaning|
|---|---|---|
|usually starts / det_ / w600k_|34118, 34325 / 34138 / 34345|Filename hints in both file rows|
|files recognized / files are not a supported|34570 / 34805, 38877|Selection and error states|
|InsightFace / licensed directly|37481, 37528 / 37506|Licence choice helper|
|SCRFD|38854|Technical/error text|
|personal or research|33104, 188979, 541815|Setup, settings and banner|
|research-model|170632, 171122|Activity presentation|
|research_only|541767|Conditional banner|
|Buffalo, calibration_upload_id|No main-chunk literal found|Names via API and separate calibration field absent in this UI|

For independent confirmation, use the compiled script's byte stream, not Unicode character positions.

```python
import re, subprocess
rev = '41198707d80dd9c66609b264a49402e012b10446'
p = 'src/sentriface/ui_static/assets/index-DoDpX1ty.js'
b = subprocess.check_output(['git', 'show', rev + ':' + p])
for s in [b'insightface', b'buffalo', b'usually starts', b'det_', b'w600k_', b'files recognized', b'calibration_upload_id']:
    print(s, [m.start() for m in re.finditer(re.escape(s), b, re.I)])
```

## Runtime and authority diagrams

```mermaid
flowchart TD
  Start[Server startup] --> Policy[Instance and network controls, custody and storage]
  Policy --> Read[Resolve active pointer or adopt complete legacy quartet]
  Read -->|invalid authority| Refuse[Stop and preserve evidence]
  Read --> Engine[Build recognition runtime]
  Engine -->|ready| Work[Ordinary licensed operations]
  Engine -->|construction fails| Gate[Restricted setup state]
  Gate -->|sibling media and no active authority| Auto[Provision or reuse Research bundle]
  Gate -->|authenticated administrator| Upload[Upload local files and accept declaration]
  Upload --> Stage[Stage quartet and fingerprint]
  Auto --> Prepare
  Stage --> Prepare[Prepare CPU sessions and signed facts]
  Previous[Verified previous bundle] --> Prepare
  Prepare --> Execute[Recheck preconditions and construct runtime]
  Execute --> State[Publish active and previous pointer]
  State --> Swap[Swap recognition components]
  Swap --> Receipt[Store receipt and synchronize]
  Receipt --> Work
```

```mermaid
flowchart LR
  Photo[Managed BGR photo] --> Detect[Letterbox and decode]
  Detect --> Quality[Quality evidence]
  Detect --> Crop[Landmarks or box fallback]
  Crop --> Encode[CHW float32 and normalized vector]
  Encode --> Search[Eligible vector search and person aggregation]
  Search --> Decision[Review and identity decisions]
  Quality --> Decision
  Decision --> DB[(SQLCipher samples and history)]
  DB --> Index[Derived search index]
  Index --> Search
  DB --> Backup[DB plus registered media archive]
  Backup --> Restore[Integrity checks and staged restore]
  Restore --> DB
  Active[Active model authority] --> Encode
  Active --> Thresholds[Hash-bound calibration]
  Thresholds --> Decision
```

Missing edge of interest is an enforced stored vector → originating recognizer relationship. A recognizer digest in calibration and a usage record on the active runtime do not supply that edge.

## Distribution diagram

```mermaid
flowchart TD
  Git[Selected source revision] --> Plan[Planner and scope]
  Locks[Dependencies, compiler inputs and caches] --> App
  Plan --> App[Frontend build and shared Nuitka app]
  App --> Inspect[Inspection, notices and smoke]
  Inspect --> Main[Commercial Inno and lifecycle]
  Main --> Qualified[Exact checkpoint and reviewed manifest]
  Qualified --> Public[Approved Commercial publication]
  Public --> Dest1[Public installer destination]
  Public --> Dest2[Source destination]
  Private[Private workflows and permission register] --> Check[Private authorization]
  Check --> PrivateBuild[Private engineering or formal packaging]
  Qualified -->|verified published reference in formal route| PrivateBuild
  App -->|engineering route| PrivateBuild
  Local[Local variant switches] --> Acquire[Archive cache and verified members]
  PrivateBuild --> Acquire
  Acquire --> Research[Research Inno with sibling payload]
  Research -->|formal private checks| PrivateDest[Private destination]
  Main --> Upgrade[Commercial transition and old media quarantine]
  Research --> First[Conditional first launch provisioning]
```

The last two branches are separate mechanisms. An installed user may depend on the sibling media before provisioning, while the activated user depends on independent bundle bytes. Local packaging capability does not establish successful publication or rights.

## Challenge table

|Initial proposition|Counter-check and resulting scope|
|---|---|
|Clean repository proves a model-free product|Recursive build directories, installed verification of the expected subset, runtime packages and generated JS require full positive closure. N28, N38.|
|Private approval covers every acquisition|Private workflow and Actions-context checks do not establish the same precondition in ordinary local runs. No evidence of actual misuse. N21, N25.|
|Commercial cannot inherit Research behavior|First-start branch is in the shared server and conditions on media and state. Inno mitigates known residue. Verify exact installs. N22–24.|
|Matching bytes imply matching legal choice|Existing-candidate search compares the pair. Different declarations or calibrations can share both hashes. N23.|
|Package names prove provenance|A name pair selects a research profile and the writer can assert provider without checking those pins. N02–04.|
|Activation guarantees identical search space|Only dimension and runtime facts are checked here. Index replacement is absent in the swap. Same-length vectors may be unrelated. N10–14.|
|Safe restore carries everything|Stored data, portable media, vault keys, licence and model authority have distinct scopes. Check each independently. N11, N24, N30.|
|Integrity always rehashes on every request|Readiness compares size and timestamp. Full authority checks have a different boundary. Loaded sessions and subsequent disk state must be tested separately. N09.|
|An old public workflow disappeared when its YAML disappeared|Live metadata contains additional records. Verify enablement, executable refs and permissions separately. N39–40.|
|A zero keyword target is safe|The reader recognizes a historical method and existing terms. Canonical component hashes depend on raw bytes. Legally relevant notices must survive. N05–08, N33–37.|

## External and off-tree evidence

Metadata observations are point-in-time and scoped to what was visible. Git refs and GitHub public REST GET requests covered repository metadata, root contents, releases, wiki availability, Pages, Actions metadata and selected administrative surfaces. No workflow dispatch or artifact-body retrieval.

* Planning only · remote dev 7e7b4a6434b5dca23afa587d340f4d15e04fcafa (tree d18985aba5f32129dc73ad0b57edcd0739aeeae1), v2-hardening-followups f3470625cbb047dc3f5bfe626a9ec5d162a0c509. Local non-shallow history showed 1 main-only and 0 dev-only commits. Diff summary was 620 changed files. Only main was audited. See [workflow filters](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/ci.yml#L10-L22) and [reuse eligibility](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_reuse.py#L91-L120).

* [Source](https://github.com/suraj-singh12/sentri-face-edge) description “Latest sentriface project from scratch to be used at edge devices.” No topics or homepage. Wiki and Pages flags false. No visible release entries.
* [Installer README](https://github.com/suraj-singh12/sentriface-edge-installers/blob/126cd9a7b8565209a0fb5fbe238c36626c356f1b/README.md) heading only, root contained only that file. No description, homepage, topics or Pages. Wiki flag true but Git wiki ref unavailable. Empty visible release list and zero listed caches or Actions artifacts.
* Private installer Git read 403 and REST repository read 404. No access inference beyond those responses. No deployed private template, grants, hosting or asset evidence verified. No authenticated review of other sites or externally maintained instructions. Marketing domains and offline materials need a separate owner inventory.
* Source listed 386 artifact records, four at this commit (backend QA Windows, macOS and Linux plus frontend Linux). 46 names starting SentriFaceEdge across all records, no Research title observed. The 44 cache prefixes were setup 29, node 14, sfe 1. Names cannot prove contents. Seven workflow records included issue-1-refresh-static.yml, release-infra-fixture.yml and windows-performance-trial.yml outside the pinned workflow tree. The release environment name was visible. Branch protection read returned 403. Reviewers, enforcement and token scope unverified.
* Local ignored Linux environment and dependencies, test caches and scratch build are separate from the tracked tree. The ORT Python package contained mul_1.onnx (130 bytes), sigmoid.onnx (103) and logreg_iris.onnx (670). These are dependency sample graph names and sizes, with no demonstrated connection to the face weights. Verify the locked Windows wheel, Nuitka decisions and installed resources independently. No hidden extension can be ruled out from an extension scan.
* [Historical upstream licence statement](https://github.com/deepinsight/insightface/blob/3e6486942a1be2da0e5b475fac375ea73264bd21/python-package/README.md#L3-L7) distinguishes library code and research weights. This citation documents the issue and grants no rights. The actual archived grant per hash remains a separate requirement. No direct model download links are reproduced here.
* OpenCV Zoo at 48b10fa505aeb51fbd127fc60a5c660040e823b7 · [YuNet terms](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/LICENSE) · [SFace terms](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/LICENSE). Directory README lines 67–69 and 61–63 respectively state the scope. OpenCV at 9377671a817f85bc1217da0ef66047ede9f47445 · [detector](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_detect.cpp#L138-L265) · [recognizer](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_recognize.cpp#L54-L81). Public AuraFace metadata lookup was blocked with 403. No weight files, supplier contact or legal clearance.



## Source excerpts and behavioral anchors

Short linked excerpts show the exact source relationships. Ellipses indicate omitted lines. These are documentary extracts, never instructions to acquire model files.

### Setup, binding and recovery

[frontend/src/components/ModelGate.jsx L85-92,166-170,301-304](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L85)

```text
   85    const researchMatch = useMemo(() => {
   86      if (!form.detectorName || !form.recognizerName) return null;
   87      const detectorName = form.detectorName.toLowerCase();
   88      const recognizerName = form.recognizerName.toLowerCase();
   89      return researchCombinations.find((item) => (
   90        item.detector_file?.toLowerCase() === detectorName
   91        && item.recognizer_file?.toLowerCase() === recognizerName
   92      )) || null;
  …
  166        // Issue #122 A8: a failed check consumes the staged uploads on the server, so a retry with
  167        // only one new file was refused ("upload reference was already consumed"). Both files are
  168        // chosen again; the usage choice, licence fields and confirmation are kept.
  169        setForm((current) => ({ ...EMPTY_FORM, organization: current.organization, licensor: current.licensor,
  170          licenseReference: current.licenseReference, licenseName: current.licenseName, accepted: current.accepted }));
  …
  301                  <ModelFileRow title="Face finder file" description="Usually starts with det_ and ends in .onnx." filename={form.detectorName} size={form.detectorSize}
  302                    loading={uploading === "detector"} disabled={Boolean(uploading) || installing} onSelect={selectModel("detector")} />
  303                  <ModelFileRow title="Face matching file" description="Usually starts with w600k_ and ends in .onnx." filename={form.recognizerName} size={form.recognizerSize}
  304                    loading={uploading === "recognizer"} disabled={Boolean(uploading) || installing} onSelect={selectModel("recognizer")} />
```

[src/sentriface/api_server.py L655-664,2373-2379,3790-3796,3828-3836](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L655)

```text
  655              "can_configure": can_configure,
  656              "combinations": MODEL_COMBINATIONS,
  657              "requirements": {
  658                  "detector": "SCRFD-compatible ONNX detector",
  659                  "recognizer": "ArcFace-compatible ONNX recognizer with 512-dimensional embeddings",
  660                  "calibration": "Optional hash-bound threshold file; built-in thresholds are used when omitted",
  661                  "checksums": "SHA-256 is required for every supplied file",
  662              },
  663              "usage": self.model_usage if ready else None,
  664              "active_bundle": active.dto() if active else None,
  …
 2373                  bundle = self.server.model_bundles.create_bundle(
 2374                      detector_upload_id=_required(payload, "detector_upload_id"),
 2375                      recognizer_upload_id=_required(payload, "recognizer_upload_id"),
 2376                      calibration_upload_id=str(payload.get("calibration_upload_id") or "").strip() or None,
 2377                      calibration_profile=choice_id,
 2378                      usage_basis=choice["usage_basis"],
 2379                      authorized_by=self.auth_user.display_name or self.auth_user.username,
  …
 3790          startup_bundle = resolve_startup_model_bundle(authority) if runtime == "onnx" else None
 3791          if startup_bundle is not None:
 3792              config = replace(
 3793                  config,
 3794                  detector_model=startup_bundle.directory / "detector.onnx",
 3795                  recognizer_model=startup_bundle.directory / "recognizer.onnx",
 3796              )
  …
 3828          if not model_ready:
 3829              try:
 3830                  if provision_bundled_research_models(server):
 3831                      model_ready = True
 3832                      model_error = ""
 3833              except Exception as exc:
 3834                  server.model_ready = False
 3835                  server.model_error = redact_log_text(str(exc).strip("'")) or "Bundled Research model provisioning failed"
 3836                  server.log_event("bundled-research-model-provisioning-failed", error=server.model_error)
```

[src/sentriface/model_setup.py L336-345,355-359,394-401,506-513](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L336)

```text
  336              "insightface-provider-baseline"
  337              if accepted_provider_baseline
  338              else "sentriface-default"
  339          ),
  340          "calibration_status": (
  341              "accepted-provider-baseline"
  342              if accepted_provider_baseline
  343              else "not-validation-calibrated"
  344          ),
  345          "calibration_profile": calibration_profile,
  …
  355          ),
  356          "thresholds": {
  357              "possible": 0.40,
  358              "likely": 0.50,
  359              "strong": 0.60,
  …
  394          raise ModelSetupError("Similarity calibration does not match the recognizer model")
  395      method = str(payload.get("calibration_method") or "validation").strip()
  396      baseline_without_fmr = method in {
  397          "sentriface-default",
  398          "insightface-provider-baseline",
  399      }
  400      dataset = str(payload.get("representative_dataset") or "").strip()
  401      target_fmr: float | None = None
  …
  506      if not isinstance(declaration, dict):
  507          raise ModelSetupError("Model usage declaration must be a JSON object")
  508      if declaration.get("schema_version") != MODEL_USAGE_SCHEMA_VERSION:
  509          raise ModelSetupError("Model usage declaration schema is unsupported")
  510      if declaration.get("terms_version") != MODEL_TERMS_VERSION:
  511          raise ModelSetupError(
  512              "Model responsibility terms changed; run sentriface-models to accept them again"
  513          )
```

[src/sentriface/model_bundle.py L546-556,559-574](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L546)

```text
  546  def _bundle_fingerprint(components: dict[str, dict[str, object]]) -> str:
  547      canonical = json.dumps(
  548          {
  549              "format_version": MODEL_BUNDLE_FORMAT_VERSION,
  550              "compatibility_version": MODEL_BUNDLE_COMPATIBILITY_VERSION,
  551              "components": components,
  552          },
  553          sort_keys=True,
  554          separators=(",", ":"),
  555      ).encode("utf-8")
  556      return hashlib.sha256(canonical).hexdigest()
  …
  559  def _bundle_identity(directory: Path, components: dict[str, dict[str, object]]) -> str:
  560      usage = _read_json_object(directory / MODEL_USAGE_FILENAME)
  561      semantic_usage = {key: value for key, value in usage.items() if key != "accepted_at"}
  562      canonical = json.dumps(
  563          {
  564              "format_version": MODEL_BUNDLE_FORMAT_VERSION,
  565              "compatibility_version": MODEL_BUNDLE_COMPATIBILITY_VERSION,
  566              "components": {
  567                  key: value
  568                  for key, value in components.items()
  569                  if key != "model_usage"
  570              },
  571              "model_usage": semantic_usage,
  572          },
  573          sort_keys=True,
  574          separators=(",", ":"),
```

[src/sentriface/model_activation.py L155-160,270-282,465-482](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L155)

```text
  155          bundle = self.authority.read_bundle(bundle_id)
  156          if bundle.fingerprint != fingerprint:
  157              raise ModelSetupError("Active model bundle fingerprint changed")
  158          if previous is not None:
  159              self.authority.read_bundle(previous)
  160          return state
  …
  270                  self._checkpoint("before_publish")
  271                  self._write_active_state(new_state)
  272                  published = True
  273                  self._checkpoint("after_publish")
  274                  old_snapshot = self.engine.replace_recognition_runtime(
  275                      config=runtime.config,
  276                      detector=runtime.detector,
  277                      embedder=runtime.embedder,
  278                      model_usage=runtime.usage,
  279                  )
  280                  swapped = True
  281                  self._checkpoint("after_runtime_swap")
  282                  receipt = _receipt(
  …
  465  def _validate_runtime_facts(value: object) -> dict[str, object]:
  466      required = {
  467          "runtime", "provider", "detector_input", "detector_outputs",
  468          "recognizer_input", "embedding_dimension", "calibration_valid",
  469          "usage_valid", "compatible",
  470      }
  471      if not isinstance(value, dict) or set(value) != required:
  472          raise ModelActivationRefused("Runtime compatibility facts are incomplete")
  473      facts = dict(value)
  474      if facts["runtime"] != "onnxruntime-cpu" or facts["provider"] != "CPUExecutionProvider":
  475          raise ModelActivationRefused("Model runtime provider is unsupported")
  476      if facts["embedding_dimension"] != 512:
  477          raise ModelActivationRefused("Recognizer must produce 512-dimensional embeddings")
  478      if any(facts[key] is not True for key in ("calibration_valid", "usage_valid", "compatible")):
  479          raise ModelActivationRefused("Model runtime compatibility validation failed")
  480      for key in ("detector_input", "recognizer_input"):
  481          shape = facts[key]
  482          if not isinstance(shape, list) or len(shape) != 4 or len(json.dumps(shape)) > 200:
```

[src/sentriface/model_provisioning.py L33-36,85-91,107-115](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L33)

```text
   33  
   34  
   35  def bundled_research_payload_dir() -> Path | None:
   36      """Return the packaged payload directory when it is present beside the executable."""
  …
   85          raise
   86  
   87  
   88  def _existing_research_bundle(authority):
   89      expected = {kind: str(spec["sha256"]) for kind, spec in RESEARCH_MODELS.items()}
   90      for bundle in authority.list_bundles(limit=100):
   91          try:
  …
  107          return False
  108      payload_dir = bundled_research_payload_dir()
  109      if payload_dir is None:
  110          return False
  111      if server.model_activation.active_state() is not None:
  112          return False
  113      paths = _validated_payload(payload_dir)
  114      authority = server.model_bundles
  115      bundle = _existing_research_bundle(authority)
```

[src/sentriface/cli.py L78-84,109-119](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L78)

```text
   78      config = _apply_similarity_calibration(config)
   79      declaration = require_model_usage_declaration(
   80          config.detector_model, config.recognizer_model
   81      )
   82      detector = OnnxScrfdDetector(
   83              model_path=config.detector_model,
   84              max_image_edge=config.max_image_edge,
  …
  109  def _apply_similarity_calibration(config: RuntimeConfig) -> RuntimeConfig:
  110      payload = load_similarity_calibration(
  111          config.recognizer_model.parent / "calibration.json",
  112          config.recognizer_model,
  113      )
  114      thresholds = payload["thresholds"]
  115      return replace(
  116          config,
  117          high_confidence=thresholds["strong"],
  118          medium_confidence=thresholds["likely"],
  119          possible_confidence=thresholds["possible"],
```

### Recognition, persistent data and security

[src/sentriface/components/onnx_components.py L108-126,168-174,192-194,573-576](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L108)

```text
  108      detector_outputs = detector_session.get_outputs()
  109      detector_output_count = len(detector_outputs)
  110      simple_output = any(
  111          len(getattr(output, "shape", [])) in {2, 3}
  112          and isinstance(getattr(output, "shape", [])[-1], int)
  113          and getattr(output, "shape", [])[-1] >= 5
  114          for output in detector_outputs
  115          if getattr(output, "shape", None)
  116      )
  117      if detector_output_count not in {6, 9} and not simple_output:
  118          raise ModelSetupError("Detector output contract is not SCRFD-compatible")
  119      recognizer_outputs = recognizer_session.get_outputs()
  120      if len(recognizer_outputs) != 1:
  121          raise ModelSetupError("Recognizer must expose exactly one embedding output")
  122      output_shape = list(getattr(recognizer_outputs[0], "shape", []))
  123      if not output_shape or output_shape[-1] != expected_embedding_dimension:
  124          raise ModelSetupError(
  125              f"Recognizer must produce {expected_embedding_dimension}-dimensional embeddings"
  126          )
  …
  168      np = _numpy()
  169      cv2 = _cv2()
  170      rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
  171      tensor = rgb.astype(np.float32)
  172      tensor = (tensor - 127.5) / 128.0       # return a number btw -1.0 to 1.0 
  173      # (ht, wt, color_channels) -> transpose -> ( color_channels, ht, wt)
  174      tensor = np.transpose(tensor, (2, 0, 1))[None, :, :, :]    
  …
  192      tensor = rgb.astype(np.float32)
  193      tensor = (tensor - 127.5) / 128.0       # tensor normalized, pixels lie in [-1,1] (-1: black, 0: grey, 1: white)
  194      # neural nw expects: (batch,channel,height,width), so post transposing (h,w,c) to (c,h,w) 
  …
  573  def _normalize(vector: list[float]) -> Embedding:
  574      norm = sum(value * value for value in vector) ** 0.5 or 1.0
  575      return tuple(value / norm for value in vector)
  576  
```

[src/sentriface/components/image_ops.py L122-143](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py#L122)

```text
  122  def align_face(image: Any, face: DetectedFace, output_size: int = 112) -> Any:
  123      """
  124      Align a detected face using its five facial landmarks.
  125      The detected landmarks are mapped to the canonical ArcFace landmark
  126      template using an affine transformation, producing a normalized
  127      face crop of the requested output size.
  128      If the transformation cannot be estimated, a simple crop is used
  129      as a fallback.
  130      """
  131      cv2 = _cv2()
  132      np = _numpy()
  133      source = np.array(face.landmarks[:5], dtype=np.float32)
  134      destination = np.array(ARCFACE_TEMPLATE, dtype=np.float32)
  135      if output_size != 112:
  136          destination *= output_size / 112.0
  137      matrix, _ = cv2.estimateAffinePartial2D(source, destination, method=cv2.LMEDS)
  138      if matrix is None:
  139          return crop_face_without_alignment(image, face, output_size)
  140      return cv2.warpAffine(
  141          image,
  142          matrix,
  143          (output_size, output_size),
```

[src/sentriface/engine.py L169-175,208-212,222-228,2329-2338](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L169)

```text
  169              )
  170              self.config = config
  171              self.detector = detector
  172              self.embedder = embedder
  173              self.quality = FaceQualityEvaluator(config)
  174              self.model_usage = dict(model_usage)
  175              return snapshot
  …
  208      def reload_after_restore(self) -> None:
  209          """Revalidate storage and republish only derived in-memory state."""
  210          self.store.initialize()
  211          self._rebuild_index()
  212  
  …
  222                  with self.metrics.timer("quality_ms"):
  223                      quality = self.quality.evaluate(image, face)
  224                  with self.metrics.timer("embed_ms"):
  225                      vector = self.embedder.encode(image_path, face)
  226                  with self.metrics.timer("search_ms"):
  227                      matches = self._search_unique_people(vector, quality_only=quality_only)
  228                  self.metrics.increment("faces_recognized")
  …
 2329      def _decide(self, matches: list[PersonMatch]) -> MatchDecision:
 2330          if not matches:
 2331              return MatchDecision.UNKNOWN
 2332          best = matches[0].score
 2333          if best >= self.config.high_confidence:
 2334              return MatchDecision.STRONG
 2335          if best >= self.config.medium_confidence:
 2336              return MatchDecision.AMBIGUOUS
 2337          return MatchDecision.UNKNOWN
 2338  
```

[src/sentriface/storage/sqlite_migrations.py L43-53,280-293](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_migrations.py#L43)

```text
   43          CREATE TABLE IF NOT EXISTS embeddings (
   44              embedding_id TEXT PRIMARY KEY,
   45              person_id TEXT NOT NULL,
   46              vector BLOB NOT NULL,
   47              quality_score REAL NOT NULL,
   48              source_image TEXT,
   49              crop_path TEXT,
   50              created_at TEXT NOT NULL,
   51              FOREIGN KEY(person_id) REFERENCES persons(person_id)
   52          );
   53  
  …
  280          CREATE TABLE IF NOT EXISTS embeddings (
  281              embedding_id TEXT PRIMARY KEY,
  282              person_id TEXT NOT NULL,
  283              vector BLOB NOT NULL,
  284              quality_score REAL NOT NULL,
  285              source_image TEXT,
  286              crop_path TEXT,
  287              created_at TEXT NOT NULL,
  288              deleted_at TEXT,
  289              purge_after TEXT,
  290              FOREIGN KEY(person_id) REFERENCES persons(person_id)
  291          )
  292          """
  293      )
```

[src/sentriface/storage/sqlite_constants.py L12-14,49-55](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_constants.py#L12)

```text
   12  SCHEMA_VERSION = 38
   13  DELETED_PERSON_RECOVERY_DAYS = 30
   14  EMBEDDING_RECOGNITION_STATES = frozenset({"GOOD", "POOR_ACCEPTED", "PROOF_ONLY"})
  …
   49  def _pack_embedding(vector: Embedding) -> bytes:
   50      return struct.pack(f"{len(vector)}f", *vector)
   51  
   52  
   53  def _unpack_embedding(payload: bytes) -> Embedding:
   54      count = len(payload) // 4
   55      return struct.unpack(f"{count}f", payload)
```

[src/sentriface/backup_service.py L50-56,66-74](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_service.py#L50)

```text
   50  PORTABLE_BACKUP_FORMAT_VERSION = 3
   51  LEGACY_PORTABLE_BACKUP_FORMAT_VERSION = 2
   52  # Invariants whose recorded findings may be reassessed under the current
   53  # integrity contract (#114). Every other recorded block remains final.
   54  _CONTRACT_REEVALUATED_INVARIANTS = frozenset({"P11-IDENTITY-003"})
   55  PORTABLE_BACKUP_EXTENSION = ".sfbackup"
   56  MAX_ARCHIVE_ENTRIES = 100_000
  …
   66  IMPORT_SAFETY_MARGIN_BYTES = 2_000_000_000
   67  MAX_ARCHIVE_EXPANSION_RATIO = 100
   68  PATH_REFERENCE_COLUMNS = (
   69      ("embeddings", "source_image"),
   70      ("embeddings", "crop_path"),
   71      ("pending_additions", "source_image"),
   72      ("pending_additions", "crop_path"),
   73      ("init_faces", "source_image"),
   74      ("init_faces", "crop_path"),
```

[src/sentriface/api_server.py L2090-2092,3907-3912,3942-3948](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2090)

```text
 2090                      reason=payload.get("reason"),
 2091                      reload_callback=self.server.engine.reload_after_restore,
 2092                  )
  …
 3907      parser.add_argument("--host", default="127.0.0.1")
 3908      parser.add_argument("--port", type=int, default=8765)
 3909      parser.add_argument("--data-dir", type=Path, default=default_data_dir())
 3910      parser.add_argument("--runtime", choices=("dev", "onnx"), default="onnx")
 3911      parser.add_argument(
 3912          "--allow-unpackaged-source-onnx",
  …
 3942      )
 3943      parser.add_argument(
 3944          "--self-test-recognizer",
 3945          type=Path,
 3946          help=argparse.SUPPRESS,
 3947      )
 3948      args = parser.parse_args()
```

[src/sentriface/licensing/authority.py L250-260](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/licensing/authority.py#L250)

```text
  250          key_id = payload.get("key_id")
  251          if not isinstance(key_id, str) or key_id not in self.public_keys:
  252              return self._refusal("license_key_unknown", machine)
  253          try:
  254              Ed25519PublicKey.from_public_bytes(self.public_keys[key_id]).verify(signature, payload_bytes)
  255          except (InvalidSignature, ValueError):
  256              return self._refusal("license_signature_invalid", machine)
  257          try:
  258              if payload["product"] != "SentriFaceEdge":
  259                  return self._refusal("license_product_mismatch", machine)
  260              license_id = str(uuid.UUID(payload["license_id"]))
```

### Packaging and publication

[packaging/linux/sentriface.service L9-14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/linux/sentriface.service#L9)

```text
    9  ExecStart=/opt/sentriface/bin/sentriface-ui --host 127.0.0.1 --port 8765 --data-dir /var/lib/sentriface --detector-model /opt/sentriface/models/detector.onnx --recognizer-model /opt/sentriface/models/recognizer.onnx
   10  Restart=on-failure
   11  RestartSec=3
   12  IPAddressDeny=any
   13  IPAddressAllow=localhost
   14  RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
```

[build_release.ps1 L326-329,338-345,409-415](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L326)

```text
  326          $NuitkaArgs = @(
  327              "--mode=standalone",
  328              "--assume-yes-for-downloads",
  329              "--output-dir=$BuildRoot",
  …
  338              "--include-package=sentriface",
  339              "--include-package=sqlcipher3",
  340              "--include-package=onnxruntime",
  341              "--include-package=cv2",
  342              "--include-package=keyring.backends.Windows",
  343              "--include-data-dir=src\sentriface\ui_static=sentriface\ui_static",
  344              "--nofollow-import-to=tkinter,hnswlib,qhnswlib",
  345              "--report=$BuildRoot\nuitka-report.xml",
  …
  409      if ($InstallerVariants -eq "Both") {
  410          $VariantList = @("Commercial", "Research")
  411      } else {
  412          $VariantList = @($InstallerVariants)
  413      }
  414      $ResearchPayload = Join-Path $BuildRoot "research-models"
  415      if ($VariantList -contains "Research") {
```

[scripts/acquire_research_models.py L157-165](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L157)

```text
  157      # Check before even reading a cached archive. The private workflows must
  158      # separately verify the exact permissions register before invoking us.
  159      if "GITHUB_ACTIONS" in os.environ:
  160          event = os.getenv("GITHUB_EVENT_PATH")
  161          private = "suraj-singh12/sentriface-edge-research-installers"
  162          if (os.getenv("GITHUB_REPOSITORY") != private or not event
  163                  or json.loads(Path(event).read_text(encoding="utf-8"))["repository"]["private"] is not True):
  164              raise RuntimeError("Research model acquisition denied outside private qualification")
  165      cache_dir.mkdir(parents=True, exist_ok=True)
```

[installer/SentriFaceEdge.iss L52-63](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L52)

```text
   52  [Files]
   53  Source: "..\build\ui.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
   54  #ifndef ResearchModels
   55  Source: "..\EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
   56  #endif
   57  Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
   58  Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
   59  Source: "..\packaging\windows\Install-OfflinePolicy.ps1"; Flags: dontcopy
   60  Source: "..\packaging\windows\Remove-OfflinePolicy.ps1"; DestDir: "{app}\support"; Flags: ignoreversion
   61  #ifdef ResearchModels
   62  Source: "..\build\research-models\*"; DestDir: "{app}\bundled-models"; Flags: ignoreversion
   63  #endif
```

[scripts/release_payload.py L65-83](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L65)

```text
   65          if path.is_symlink() or path.is_junction():
   66              raise ValueError("Linked files are forbidden in a release payload")
   67          if path.is_file():
   68              name = path.relative_to(distribution).as_posix()
   69              relative_file(name)
   70              if name == PUBLIC_CA_BUNDLE:
   71                  verify_public_certificates(path)
   72              files[name] = digest(path)
   73      validate_files(files)
   74      return files
   75  
   76  
   77  def verify_installed(installed: Path, files: dict) -> None:
   78      validate_files(files)
   79      for name, checksum in files.items():
   80          source = installed / name
   81          if (any(path.is_symlink() or path.is_junction()
   82                  for path in [source, *source.parents] if path != installed.parent)
   83                  or not source.is_file() or digest(source) != checksum):
```

[scripts/release_pipeline.py L394-402,1204-1209,1215-1218](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L394)

```text
  394  def load_destinations(root: Path = ROOT) -> list[Destination]:
  395      data = json.loads((root / DESTINATIONS).read_text(encoding="utf-8"))
  396      destinations = [Destination(**item) for item in data["destinations"]]
  397      editions = sorted((item.edition, item.private) for item in destinations)
  398      if editions != [("commercial", False), ("commercial", False), ("research", True)]:
  399          raise ReleaseError("Destinations must be two public Commercial repositories and one private Research repository")
  400      if len({item.repository.lower() for item in destinations}) != 3:
  401          raise ReleaseError("Release destinations must be three different repositories")
  402      return destinations
  …
 1204          require_commercial_approvals(ROOT)
 1205          public = [d for d in destinations if d.edition == "commercial"]
 1206          github = GitHub(_tokens(public, args.source_repository))
 1207          if args.command == "preflight":
 1208              states = preflight(github, public, version, args.commit)
 1209              print(json.dumps(states, indent=2))
  …
 1215          elif args.command == "publish":
 1216              require_reviewed_manifest(args.commercial, args.approved_manifest_sha256)
 1217              result = publish_commercial(github, public, version, args.commit, args.commercial,
 1218                                          source_repository=args.source_repository, require_current=require_current)
```

## Call and import evidence

Python AST expressions indexed by final name. These are syntactic edges. Names can resolve differently under dynamic dispatch. Bound methods passed as callbacks are corroborated in source. The CLI factory passed at [src/sentriface/api_server.py L526-531](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L526) and restore callback at [src/sentriface/api_server.py L2091](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2091) are important examples.

|Symbol|Definition|Non-test calls by file and line|
|---|---|---|
|resolve_startup_model_bundle|[src/sentriface/model_activation.py L427](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L427)|[src/sentriface/api_server.py L3790](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3790) · [src/sentriface/cli.py L392](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L392)|
|adopt_legacy_live_bundle|[src/sentriface/model_bundle.py L305](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L305)|[src/sentriface/model_activation.py L113,436](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L113)|
|build_onnx_engine|[src/sentriface/cli.py L47](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L47)|[src/sentriface/api_server.py L3803](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3803) · [src/sentriface/cli.py L433,825](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L433)|
|build_onnx_recognition_runtime_from_config|[src/sentriface/cli.py L72](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L72)|[src/sentriface/cli.py L48,69](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L48)|
|_apply_similarity_calibration|[src/sentriface/cli.py L109](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L109)|[src/sentriface/cli.py L78](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L78)|
|load_similarity_calibration|[src/sentriface/model_setup.py L375](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L375)|[src/sentriface/cli.py L110](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L110) · [src/sentriface/model_bundle.py L318](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L318) · [src/sentriface/model_setup.py L287](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L287)|
|require_model_usage_declaration|[src/sentriface/model_setup.py L490](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L490)|[src/sentriface/cli.py L79](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L79) · [src/sentriface/model_bundle.py L317](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L317)|
|validate_onnx_runtime_pair|[src/sentriface/components/onnx_components.py L95](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L95)|[src/sentriface/cli.py L94](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L94)|
|_write_default_similarity_thresholds|[src/sentriface/model_setup.py L324](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L324)|[src/sentriface/model_setup.py L316](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L316)|
|install_local_models|[src/sentriface/model_setup.py L198](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L198)|[src/sentriface/model_setup.py L292](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L292)|
|install_local_model_bundle|[src/sentriface/model_setup.py L237](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L237)|[src/sentriface/model_bundle.py L218](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L218) · [src/sentriface/model_setup.py L172](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L172)|
|install_models|[src/sentriface/model_setup.py L550](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L550)|[src/sentriface/model_setup.py L228](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L228)|
|create_bundle|[src/sentriface/model_bundle.py L184](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L184)|[src/sentriface/api_server.py L2373](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2373) · [src/sentriface/model_provisioning.py L121](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L121)|
|_component_records|[src/sentriface/model_bundle.py L536](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L536)|[src/sentriface/model_bundle.py L236,326](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L236)|
|_bundle_fingerprint|[src/sentriface/model_bundle.py L546](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L546)|[src/sentriface/model_bundle.py L237,342,410](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L237)|
|_bundle_identity|[src/sentriface/model_bundle.py L559](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L559)|[src/sentriface/model_bundle.py L238,327,515](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L238)|
|provision_bundled_research_models|[src/sentriface/model_provisioning.py L99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L99)|[src/sentriface/api_server.py L3830](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3830)|
|prepare_model_activation|[src/sentriface/model_activation.py L162](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L162)|[src/sentriface/api_server.py L2385,2405](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2385) · [src/sentriface/model_activation.py L211](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L211) · [src/sentriface/model_provisioning.py L141](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L141)|
|prepare_rollback|[src/sentriface/model_activation.py L207](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L207)|[src/sentriface/api_server.py L2411](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2411)|
|replace_recognition_runtime|[src/sentriface/engine.py L153](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L153)|[src/sentriface/model_activation.py L274](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L274)|
|restore_recognition_runtime|[src/sentriface/engine.py L177](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L177)|[src/sentriface/model_activation.py L294](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L294)|
|_detector_tensor|[src/sentriface/components/onnx_components.py L167](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L167)|[src/sentriface/components/onnx_components.py L61](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L61)|
|_decode_scrfd|[src/sentriface/components/onnx_components.py L235](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L235)|[src/sentriface/components/onnx_components.py L63](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L63)|
|_arcface_tensor|[src/sentriface/components/onnx_components.py L187](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L187)|[src/sentriface/components/onnx_components.py L89](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L89)|
|align_face|[src/sentriface/components/image_ops.py L122](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py#L122)|[src/sentriface/components/image_ops.py L83](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py#L83)|
|_rebuild_index|[src/sentriface/engine.py L2069](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L2069)|[scripts/m8_record_acceptance.py L1731](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L1731) · [src/sentriface/engine.py L205,211,434,737,1005,1024,1074,1084,1144,1154,1178,1201,1225,1257,1281,1343,1350,1896](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L205)|
|_search_unique_people|[src/sentriface/engine.py L2259](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L2259)|[src/sentriface/engine.py L227,289,1582,2112](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L227)|
|_pack_embedding|[src/sentriface/storage/sqlite_constants.py L49](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_constants.py#L49)|[src/sentriface/storage/sqlite_store.py L7702,7750,8075](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_store.py#L7702)|
|_unpack_embedding|[src/sentriface/storage/sqlite_constants.py L53](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_constants.py#L53)|[src/sentriface/storage/sqlite_helpers.py L95,4134,4166,4291](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_helpers.py#L95) · [src/sentriface/storage/sqlite_store.py L2756,2874,3093,8431,8436](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_store.py#L2756)|
|restore_backup|[src/sentriface/backup_service.py L799](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_service.py#L799)|[src/sentriface/api_server.py L2086](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2086)|
|export_encrypted_backup|[src/sentriface/backup_service.py L721](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_service.py#L721)|[scripts/m8_record_acceptance.py L579](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L579) · [src/sentriface/api_server.py L2442](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2442) · [src/sentriface/recovery.py L561](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/recovery.py#L561)|
|load_destinations|[scripts/release_pipeline.py L394](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L394)|[scripts/release_pipeline.py L1173](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1173)|
|assemble_commercial|[scripts/release_pipeline.py L127](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L127)|[scripts/release_pipeline.py L1164](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1164)|
|verify_commercial|[scripts/release_pipeline.py L250](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L250)|[scripts/release_pipeline.py L717,735,1169](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L717)|
|publish_commercial|[scripts/release_pipeline.py L729](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L729)|[scripts/release_pipeline.py L1217](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1217)|
|research_authorize|[scripts/release_pipeline.py L821](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L821)|[scripts/release_pipeline.py L1186](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1186)|
|publish_research|[scripts/release_pipeline.py L993](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L993)|[scripts/release_pipeline.py L1200](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1200)|
|verify_lifecycle|[scripts/release_pipeline.py L224](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L224)|[scripts/release_pipeline.py L244,884,961](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L244)|
|validate_files|[scripts/release_payload.py L41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L41)|[scripts/release_payload.py L73,78](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L73) · [scripts/release_pipeline.py L181,243](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L181)|
|verify_installed|[scripts/release_payload.py L77](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L77)|[scripts/release_payload.py L92,120](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L92)|

|Imported module|From-import evidence outside tests|
|---|---|
|sentriface.backup_service|[scripts/create_synthetic_installation_fixture.py L14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/create_synthetic_installation_fixture.py#L14) · [src/sentriface/api_payloads.py L21](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_payloads.py#L21) · [src/sentriface/api_server.py L47](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L47) · [src/sentriface/cli.py L20](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L20) · [src/sentriface/recovery.py L27](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/recovery.py#L27) · [src/sentriface/storage/sqlite_store.py L17](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_store.py#L17)|
|sentriface.components.hnsw_index|[src/sentriface/cli.py L13](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L13) · [src/sentriface/cli.py L125](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L125)|
|sentriface.components.image_ops|[src/sentriface/components/dev_components.py L8](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/dev_components.py#L8) · [src/sentriface/components/onnx_components.py L6](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L6) · [src/sentriface/engine.py L11](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L11)|
|sentriface.components.linear_index|[src/sentriface/cli.py L14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L14) · [src/sentriface/engine.py L12](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L12)|
|sentriface.components.onnx_components|[src/sentriface/cli.py L15](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L15)|
|sentriface.licensing.authority|[scripts/m8_record_acceptance.py L25](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L25) · [src/sentriface/api_server.py L84](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L84)|
|sentriface.model_activation|[src/sentriface/api_server.py L99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L99) · [src/sentriface/cli.py L25](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L25)|
|sentriface.model_bundle|[scripts/qa_browser.py L142](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/qa_browser.py#L142) · [src/sentriface/api_server.py L104](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L104) · [src/sentriface/cli.py L26](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L26) · [src/sentriface/model_activation.py L19](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L19)|
|sentriface.model_errors|[src/sentriface/api_server.py L105](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L105) · [src/sentriface/model_bundle.py L16](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L16) · [src/sentriface/model_provisioning.py L17](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L17)|
|sentriface.model_provisioning|[src/sentriface/api_server.py L115](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L115)|
|sentriface.model_setup|[scripts/fetch_models.py L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/fetch_models.py#L1) · [src/sentriface/api_server.py L116](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L116) · [src/sentriface/cli.py L24](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L24) · [src/sentriface/model_bundle.py L17](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L17)|

## Existing test anchors

Selected static test names and definition lines. A test can depend on patched factories, synthetic files or opt-in resources. No test execution or efficacy claim. The report supplies additional required cases by decision.

|Existing file|Examples from the pinned tree|
|---|---|
|[tests/test_auth_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py)|[`test_combined_operator_technician_has_both_capabilities_without_recovery`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py#L177) · [`test_expired_person_refuses_an_authenticated_direct_restore`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py#L196) · [`test_disaster_recovery_requires_explicit_administrator_acknowledgement`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py#L279) · [`test_person_notes_save_preserves_an_archived_graph_neighbor`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py#L21)|
|[tests/test_backup_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py)|[`test_recovery_code_is_returned_before_first_copy_verification`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py#L21) · [`test_restore_is_admin_only_session_attributed_and_model_independent`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py#L91) · [`test_backup_list_reports_last_committed_data_change`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py#L133) · [`test_encrypted_download_import_and_wrong_password_cleanup`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py#L149)|
|[tests/test_backup_crypto.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py)|[`test_round_trip_streams_and_authenticates_file`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py#L16) · [`test_wrong_passphrase_does_not_publish_plaintext`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py#L32) · [`test_tampered_ciphertext_is_rejected_and_cleaned_up`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py#L49) · [`test_short_passphrase_is_rejected_without_output`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py#L66)|
|[tests/test_backup_service.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py)|[`test_restore_replaces_database_rewrites_paths_and_creates_safety_backup`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py#L334) · [`test_manifest_cannot_silently_omit_a_database_file_reference`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py#L417) · [`test_future_manifest_version_is_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py#L433) · [`test_manifest_rejects_unknown_and_duplicate_registry_bindings`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py#L451)|
|[tests/test_browser_operator_flows.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py)|[`test_cancel_check_drops_late_result_and_releases_its_staging`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L442) · [`test_event_viewer_zoom_doubles_fitted_photograph_and_restores_thumbnail`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L769) · [`test_legacy_event_with_implicit_relation_can_be_corrected`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L956) · [`test_archive_restore_and_delete_keep_history`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L1165)|
|[tests/test_ci_installer.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py)|[`test_workflow_gates_installer_but_not_failure_reports`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py#L84) · [`test_validated_artifact_only`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py#L29) · [`test_generated_frontend_change_is_recorded`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py#L38) · [`test_unexpected_dirty_tree_is_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py#L54)|
|[tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py)|[`test_build_metadata_and_native_inputs_require_commercial_acceptance`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L67) · [`test_shared_snapshot_covers_contract_and_wiring_changes`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L155) · [`test_inspected_installer_must_match_published_bytes`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L247) · [`test_public_ci_never_caches_or_uploads_research_weights`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L275)|
|[tests/test_ci_plan.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py)|[`test_formal_release_route_requires_exact_numeric_push`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L104) · [`test_plan`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L27) · [`test_protected_targets_keep_full_checks`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L31) · [`test_register_cannot_lose_blockers`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L37)|
|[tests/test_ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py)|[`test_changed_contract`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py#L91) · [`test_verified_landing`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py#L69) · [`test_refuse_invalid_evidence`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py#L81)|
|[tests/test_cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py)|[`test_missing_onnx_model_is_user_facing_error`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py#L108) · [`test_recognize_batch_json_output`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py#L173) · [`test_restore_person_cli_refuses_expired_profile`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py#L229) · [`test_face_delete_cli_creates_backup_and_supports_restore`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py#L249)|
|[tests/test_engine.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py)|[`test_add_and_recognize_same_image`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py#L37) · [`test_prepare_face_addition_preserves_selected_detection_index`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py#L125) · [`test_prepare_face_addition_rejects_stale_index`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py#L144) · [`test_initialize_creates_missing_runtime_storage`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py#L24)|
|[tests/test_init_workflow.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py)|[`test_cancel_targeted_draft_with_restored_source_anchor_cleans_only_owned_media`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py#L51) · [`test_group_representative_embedding_is_normalized_centroid`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py#L167) · [`test_discard_queue_session_preserves_files_used_by_embeddings`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py#L579) · [`test_processing_failure_retains_same_targeted_draft_for_processing_retry`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py#L20)|
|[tests/test_installation_fixture.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_fixture.py)|[`test_fixture_is_populated_and_capturable`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_fixture.py#L7)|
|[tests/test_installation_state.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py)|[`test_compare_refuses_changed_or_missing_authority`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py#L33) · [`test_transient_model_uploads_are_outside_preservation_scope`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py#L67) · [`test_compare_preserves_shared_rows_against_additive_schema`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py#L18) · [`test_compare_allows_only_operational_login_bookkeeping`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py#L43)|
|[tests/test_issue122_model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py)|[`test_missing_file_status_message_names_only_the_bundle_file`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L60) · [`test_duplicate_bundle_error_carries_the_existing_bundle`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L148) · [`test_real_models_cancel_reselect_check_again_activate_and_reselect_active`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L166) · [`test_failures_map_to_stable_codes_and_plain_messages`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L39)|
|[tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py)|[`test_prepare_does_not_activate_and_execute_is_atomic_and_idempotent`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L83) · [`test_explicit_rollback_retains_known_good_bundle`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L122) · [`test_failure_after_publication_restores_runtime_and_active_state`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L134) · [`test_corrupted_bundle_and_actor_spoof_are_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L148)|
|[tests/test_model_bundle_authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py)|[`test_valid_bundle_is_immutable_bounded_and_does_not_mutate_database`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L26) · [`test_malformed_and_missing_bundle_components_are_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L56) · [`test_unknown_manifest_fields_are_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L85) · [`test_duplicate_and_ambiguous_bundle_authority_are_refused`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L157)|
|[tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py)|[`test_model_upload_streams_locally_and_calculates_sha256`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L20) · [`test_missing_onnx_models_start_authenticated_setup_mode`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L58) · [`test_removed_model_file_returns_active_session_to_setup`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L114)|
|[tests/test_model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py)|[`test_existing_active_model_is_never_replaced`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L22) · [`test_corrupt_payload_fails_closed_before_upload`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L31) · [`test_payload_path_is_present_beside_executable`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L44) · [`test_research_payload_creates_bundle_and_activation_request`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L54)|
|[tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py)|[`test_model_bundle_install_retains_custom_declaration`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L292) · [`test_verified_model_is_reused_without_download`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L25) · [`test_failed_verification_preserves_existing_model`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L50) · [`test_research_declaration_is_bound_to_exact_model_hashes`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L81)|
|[tests/test_offline_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py)|[`test_macos_entitlements_allow_server_but_not_network_client`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py#L12) · [`test_linux_service_denies_every_address_except_loopback`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py#L19) · [`test_windows_policy_is_exact_executable_outbound_block`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py#L28)|
|[tests/test_onnx_compatibility.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py)|[`test_supported_detector_and_recognizer_contracts_are_bounded`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py#L32) · [`test_wrong_embedding_detector_or_provider_contract_refuses`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py#L41)|
|[tests/test_p14_licensing.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py)|[`test_valid_license_activates_and_status_never_returns_token`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py#L76) · [`test_noncanonical_and_duplicate_payload_refuse`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py#L114) · [`test_invalid_activation_never_replaces_existing_token`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py#L155) · [`test_license_routes_have_explicit_capabilities_and_recovery_exemptions`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py#L181)|
|[tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py)|[`test_reused_commercial_reference_passes_the_private_static_inspection_handoff`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L416) · [`test_dependency_inventory_uses_license_classifier_when_fields_are_absent`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L38) · [`test_one_release_version_authority_drives_python_build_and_installer`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L45) · [`test_release_tag_guard_fails_cleanly_without_git_describe`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L55)|
|[tests/test_qa_foundation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py)|[`test_qa_o01_correct_and_wrong_expectation`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py#L13) · [`test_qa_d01_disposable_repeat`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py#L22) · [`test_registry_targets_exist`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py#L33) · [`test_verified_pair_rejects_search_labels`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py#L43)|
|[tests/test_qa_journey.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py)|[`test_model_inputs_require_authorization_and_hash`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L15) · [`test_actual_source_launch_restart_missing_models_is_blocked`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L146) · [`test_execution_errors_never_pass`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L30) · [`test_no_disposable_selection_is_blocked`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L45)|
|[tests/test_queue_regrouping.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py)|[`test_rollback_includes_all_membership_groups_and_selection`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py#L113) · [`test_stale_requests_replay_and_operation_id_reuse`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py#L125) · [`test_preserves_exact_draft_when_reordered_and_reconfirms_changed_details`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py#L47) · [`test_rejects_unrelated_or_duplicate_detail_source`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py#L63)|
|[tests/test_recognition_lifecycle_filter.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_lifecycle_filter.py)|[`test_stale_index_match_is_suppressed_after_archive`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_lifecycle_filter.py#L23) · [`test_stale_index_embedding_is_remapped_to_current_active_owner`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_lifecycle_filter.py#L34)|
|[tests/test_recognition_references.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py)|[`test_bootstrap_and_enrolled_use_one_source_contract_and_independent_vectors`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py#L51) · [`test_people_collection_reuses_authority_without_changing_source_bound_payload`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py#L86) · [`test_ack_and_legacy_controller_cannot_bypass_admission`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py#L170) · [`test_quality_cap_retire_restore_and_exact_retry`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py#L182)|
|[tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py)|[`test_only_exact_release_branches_are_release_refs`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L203) · [`test_release_branch_must_match_configured_version`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L208) · [`test_one_version_file_is_the_only_version_authority`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L222) · [`test_release_workflow_triggers_and_credential_boundaries`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L236)|
|[tests/test_release_self_test.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py)|[`test_release_self_test_exercises_runtime_and_cleans_owned_credential`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py#L12) · [`test_release_self_test_refuses_an_unowned_data_root`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py#L45)|
|[tests/test_research_model_acquisition.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py)|[`test_extract_verified_requires_exact_member_identity`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L10) · [`test_acquire_writes_provenance_and_notice`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L36) · [`test_acquire_replaces_cached_archive_that_fails_identity`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L61) · [`test_acquire_replaces_cached_archive_that_fails_zip_integrity`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L95)|
|[tests/test_source_launcher.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py)|[`test_macos_source_launcher_has_an_explicit_non_product_authority`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py#L16) · [`test_source_launcher_refuses_linux_installed_product_directory`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py#L43) · [`test_reset_removes_readonly_dev_bundle_and_only_dev_keys`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py#L63) · [`test_reset_refuses_other_authorities_and_symlink_root`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py#L92)|
|[tests/test_storage.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py)|[`test_v28_embedding_and_queue_policy_migrate_without_history_loss`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py#L54) · [`test_v34_migration_recomputes_legacy_status_from_usable_samples`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py#L145) · [`test_failed_migration_reuses_and_reverifies_pre_migration_backup`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py#L322) · [`test_recognition_details_are_saved_for_embedding`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py#L509)|
|[tests/test_storage_upgrade_recovery.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py)|[`test_convert_versioned_library_and_upgrade_without_losing_history`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py#L61) · [`test_future_plaintext_schema_is_refused_without_writing_source`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py#L82) · [`test_interrupted_encryption_publish_keeps_populated_live_library`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py#L97) · [`test_previous_interrupted_conversion_is_reconciled_before_boot`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py#L121)|
|[tests/test_support_package.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py)|[`test_package_is_diagnostic_only_and_contains_no_identity_details`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py#L16) · [`test_export_requires_technical_capability`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py#L75)|
|[tests/test_ui.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py)|[`test_people_collection_skips_empty_portrait_work_without_changing_the_payload`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py#L46) · [`test_people_collection_contract_owns_statistics_sorting_and_identity_actions`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py#L65) · [`test_relationship_graph_contract_is_versioned_and_supplies_layout_depth`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py#L83) · [`test_profile_note_contract_exposes_stable_mention_occurrences`](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py#L99)|

## Secondary alias and digest reconciliation

64 ordered case-insensitive literal alternatives over paths and every blob, including two complete SHA-256 values recovered from the pinned provisioning contract. The pass records one alternative per match and counts unique paths. A shorter or overlapping term can have further matches within a longer one. For independent single-term expansion use `git grep -ilF` at the revision and search names separately. 107 relevant Python AST string constants under the secondary vendor probe. No additional AST-only vendor file, encoded vendor hit from the URL-safe probe or previously unclassified file surfaced. A hash mention is evidence of a contract or record, never proof that bytes were read. No model content entered the audit.

|Term|Files|Exact coordinates for bounded results, path count otherwise|
|---|---:|---|
|`buffalo-s-research`|5|[src/sentriface/model_setup.py L29,38](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L29) · [tests/test_browser_operator_flows.py L3936](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L3936) · [tests/test_issue122_model_errors.py L104](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L104) · [tests/test_model_activation.py L195](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L195) · [tests/test_model_bundle_authority.py L42,168,189,297](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L42)|
|`buffalo-l-research`|2|[src/sentriface/model_setup.py L30,48](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L30) · [tests/test_model_setup.py L234](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L234)|
|`buffalo-m-research`|1|[src/sentriface/model_setup.py L31,58](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L31)|
|`scrfd500m-r50-research`|6|[docs/p14/P14_PACKAGING_LICENSING_DESIGN.md L105](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md#L105) · [models/calibration-w600k_r50.json L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L3) · [models/calibration.json L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L3) · [src/sentriface/model_provisioning.py L31](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L31) · [src/sentriface/model_setup.py L32,68](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L32) · [tests/test_model_setup.py L254,307](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L254)|
|`insightface-commercial`|3|[frontend/src/components/ModelGate.jsx L350](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L350) · [src/sentriface/model_setup.py L83](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L83) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1)|
|`compatible-commercial`|3|[frontend/src/components/ModelGate.jsx L351](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L351) · [src/sentriface/model_setup.py L91](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L91) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1)|
|`compatible-permissive`|3|[frontend/src/components/ModelGate.jsx L352](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L352) · [src/sentriface/model_setup.py L99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L99) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1)|
|`insightface-provider-baseline`|3|[models/calibration-w600k_r50.json L2](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L2) · [models/calibration.json L2](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L2) · [src/sentriface/model_setup.py L336,398](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L336)|
|`accepted-provider-baseline`|4|[models/calibration-w600k_r50.json L4](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L4) · [models/calibration.json L4](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L4) · [src/sentriface/model_setup.py L341](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L341) · [tests/test_model_setup.py L246](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L246)|
|`sentriface-default`|2|[src/sentriface/model_setup.py L338,397](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L338) · [tests/test_model_setup.py L212](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L212)|
|`noncommercial-research`|17|[docs/DEVELOPMENT_MODE.md L111,229,379](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L111) · [docs/examples/model-onboarding/research-use.example.json L10](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json#L10) · [frontend/src/components/ModelStatusSection.jsx L12,88](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx#L12) · [models/MODELS.md L61](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L61) · [models/model-usage.json L19](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json#L19) · [scripts/acquire_research_models.py L179](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L179) · [src/sentriface/api_server.py L3382](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3382) · [src/sentriface/model_provisioning.py L126](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L126) · [src/sentriface/model_setup.py L24,44,54,64,74,193](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L24) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1) · [tests/test_browser_operator_flows.py L3936](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L3936) · [tests/test_model_activation.py L196](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L196) · [tests/test_model_bundle_authority.py L43,66,76,141,169,190,207,219,229,286,298](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L43) · [tests/test_model_provisioning.py L109](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L109) · [tests/test_model_setup.py L96,104,177,185,203,235,283,308](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L96) · [tests/test_qa_journey.py L22](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L22) · [tests/test_support_package.py L39](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py#L39)|
|`commercial-license`|9|[docs/DEVELOPMENT_MODE.md L385](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L385) · [docs/examples/model-onboarding/README.md L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/README.md#L7) · [docs/examples/model-onboarding/commercial-license.example.json Lpath,12](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/commercial-license.example.json) · [frontend/src/components/ModelGate.jsx L227,317–318](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L227) · [frontend/src/components/ModelStatusSection.jsx L13](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx#L13) · [models/MODELS.md L49](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L49) · [src/sentriface/model_setup.py L23,87,95,148,153,453](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L23) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1) · [tests/test_model_setup.py L129](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L129)|
|`permissive-license`|10|[docs/DEVELOPMENT_MODE.md L385](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L385) · [docs/README.md L122](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/README.md#L122) · [docs/examples/model-onboarding/README.md L8](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/README.md#L8) · [docs/examples/model-onboarding/permissive-license.example.json Lpath,11](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/permissive-license.example.json) · [frontend/src/components/ModelGate.jsx L228,319](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L228) · [frontend/src/components/ModelStatusSection.jsx L14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx#L14) · [models/MODELS.md L66](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L66) · [src/sentriface/model_setup.py L25,103,158,457](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L25) · [src/sentriface/ui_static/assets/index-DoDpX1ty.js L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js#L1) · [tests/test_model_setup.py L149](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L149)|
|`detector.onnx`|21|Across the tree, including tests. Use the ledger and single-term expansion.|
|`recognizer.onnx`|19|Across the tree, including tests. Use the ledger and single-term expansion.|
|`calibration.json`|11|[docs/ARCHITECTURE_STATE.md L117](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ARCHITECTURE_STATE.md#L117) · [docs/historical/engineering_assessment_prepackaging_branch.md L94](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md#L94) · [models/CALIBRATION.md L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/CALIBRATION.md#L3) · [models/MODELS.md L29,36,47](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L29) · [models/calibration.json Lpath](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json) · [src/sentriface/api_server.py L604](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L604) · [src/sentriface/cli.py L111](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L111) · [src/sentriface/model_setup.py L18,384](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L18) · [tests/test_model_bundle_authority.py L80–81,148](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L80) · [tests/test_model_onboarding_api.py L129](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L129) · [tests/test_model_setup.py L158,182,208,240,264](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L158)|
|`calibration-w600k_r50.json`|2|[docs/DEVELOPMENT_MODE.md L220](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L220) · [models/calibration-w600k_r50.json Lpath](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json)|
|`model-usage.json`|11|[docs/ARCHITECTURE_STATE.md L117](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ARCHITECTURE_STATE.md#L117) · [docs/historical/engineering_assessment_prepackaging_branch.md L94](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md#L94) · [models/MODELS.md L36,68](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L36) · [models/model-usage.json Lpath](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json) · [src/sentriface/api_server.py L605](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L605) · [src/sentriface/model_setup.py L19,497,504](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L19) · [tests/test_browser_operator_flows.py L3921](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L3921) · [tests/test_model_activation.py L171](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L171) · [tests/test_model_onboarding_api.py L129](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L129) · [tests/test_model_provisioning.py L107](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L107) · [tests/test_model_setup.py L314](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L314)|
|`model_authority`|0||
|`.model-authority`|9|[docs/ARCHITECTURE_STATE.md L117](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ARCHITECTURE_STATE.md#L117) · [scripts/capture_installation_state.py L36,38](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/capture_installation_state.py#L36) · [scripts/rehearse_windows_installer_lifecycle.ps1 L134,140](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1#L134) · [src/sentriface/model_bundle.py L31](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L31) · [tests/test_browser_operator_flows.py L4090](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L4090) · [tests/test_installation_state.py L70–72](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py#L70) · [tests/test_issue122_model_errors.py L18,27,50](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L18) · [tests/test_model_onboarding_api.py L49](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L49) · [tests/test_source_launcher.py L68](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py#L68)|
|`model_combinations`|3|[src/sentriface/api_server.py L116,656,2367](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L116) · [src/sentriface/model_setup.py L35](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L35) · [tests/test_model_setup.py L13,253](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L13)|
|`calibration_profile`|10|[models/calibration-w600k_r50.json L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L3) · [models/calibration.json L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L3) · [src/sentriface/api_server.py L2377](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2377) · [src/sentriface/model_bundle.py L190,226](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L190) · [src/sentriface/model_provisioning.py L31,125](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L31) · [src/sentriface/model_setup.py L246,319,328,331,345](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L246) · [tests/test_browser_operator_flows.py L3936](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L3936) · [tests/test_model_activation.py L195](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py#L195) · [tests/test_model_bundle_authority.py L42,65,75,140,168,189,206,218,228,285,297](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py#L42) · [tests/test_model_setup.py L234,307](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L234)|
|`recognizer_sha256`|14|[docs/DEVELOPMENT_MODE.md L378](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L378) · [docs/examples/model-onboarding/calibration-thresholds.example.json L3](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/calibration-thresholds.example.json#L3) · [docs/examples/model-onboarding/commercial-license.example.json L6](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/commercial-license.example.json#L6) · [docs/examples/model-onboarding/permissive-license.example.json L6](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/permissive-license.example.json#L6) · [docs/examples/model-onboarding/research-use.example.json L6](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json#L6) · [models/CALIBRATION.md L9](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/CALIBRATION.md#L9) · [models/calibration-w600k_r50.json L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L7) · [models/calibration.json L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L7) · [scripts/qa_foundation.py L123](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/qa_foundation.py#L123) · [src/sentriface/model_bundle.py L223](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L223) · [src/sentriface/model_provisioning.py L153](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L153) · [src/sentriface/model_setup.py L177,204,226,243,258,297,326,334,378,387,389](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L177) · [tests/test_model_setup.py L95,128,148,163,174,202,211,233,268,280,306](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L95) · [tests/test_qa_journey.py L34,211](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py#L34)|
|`w600k_r50`|17|[FINAL-CORRECTIONS-STATE.md L10,23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md#L10) · [docs/DEVELOPMENT_MODE.md L104,219,377](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L104) · [docs/LICENSING.md L95](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L95) · [docs/p14/P14_PACKAGING_LICENSING_DESIGN.md L103](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md#L103) · [models/calibration-w600k_r50.json L5](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L5) · [packaging/release/research-installers/research-model-permissions.json L18](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L18) · [scripts/acquire_research_models.py L27,39](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L27) · [scripts/inspect_installed_variant.ps1 L21,87](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L21) · [scripts/inspect_release_artifacts.py L36](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L36) · [scripts/m8_record_acceptance.py L1490](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L1490) · [src/sentriface/model_provisioning.py L26](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L26) · [src/sentriface/model_setup.py L53,63,73](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L53) · [tests/test_browser_operator_flows.py L4062](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L4062) · [tests/test_issue122_model_errors.py L96,161](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L96) · [tests/test_model_provisioning.py L37,67,74](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L37) · [tests/test_model_setup.py L257](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L257) · [tests/test_research_model_acquisition.py L46,51,78,82,111,115](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L46)|
|`w600k_mbf`|2|[docs/examples/model-onboarding/research-use.example.json L5](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json#L5) · [src/sentriface/model_setup.py L43](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L43)|
|`det_500m`|19|Across the tree, including tests. Use the ledger and single-term expansion.|
|`det_2.5g`|1|[src/sentriface/model_setup.py L62](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L62)|
|`det_10g`|1|[src/sentriface/model_setup.py L52](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L52)|
|`antelope`|2|[models/MODELS.md L19](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L19) · [src/sentriface/model_setup.py L86](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L86)|
|`buffalo_l`|7|[FINAL-CORRECTIONS-STATE.md L10](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md#L10) · [docs/LICENSING.md L96](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L96) · [models/MODELS.md L16](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L16) · [packaging/release/research-installers/research-model-permissions.json L20](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L20) · [scripts/acquire_research_models.py L28–29](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L28) · [src/sentriface/model_setup.py L49,65](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L49) · [tests/test_research_model_acquisition.py L44,52,79,81,112,114](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L44)|
|`buffalo_m`|2|[models/MODELS.md L16](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L16) · [src/sentriface/model_setup.py L59](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L59)|
|`buffalo_s`|10|[FINAL-CORRECTIONS-STATE.md L10](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md#L10) · [docs/LICENSING.md L95](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L95) · [docs/examples/model-onboarding/research-use.example.json L2](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json#L2) · [models/MODELS.md L15](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L15) · [packaging/release/research-installers/research-model-permissions.json L9](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L9) · [scripts/acquire_research_models.py L21–22](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L21) · [src/sentriface/model_setup.py L39](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L39) · [tests/test_issue122_model_errors.py L165](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L165) · [tests/test_model_onboarding_api.py L76](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L76) · [tests/test_research_model_acquisition.py L41,49,71,76,105,109](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L41)|
|`webface600k`|2|[scripts/acquire_research_models.py L32](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L32) · [src/sentriface/model_setup.py L41,51,61,71](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L41)|
|`inswapper`|0||
|`glintr100`|0||
|`1k3d68`|0||
|`2d106det`|0||
|`scrfd`|20|Across the tree, including tests. Use the ledger and single-term expansion.|
|`arcface`|14|[README.md L31](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/README.md#L31) · [docs/DEVELOPMENT_MODE.md L59,334](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L59) · [docs/IMPLEMENTATION_PLAN.md L413](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/IMPLEMENTATION_PLAN.md#L413) · [docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md L34](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md#L34) · [docs/historical/engineering_assessment_prepackaging_branch.md L33,96](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md#L33) · [models/MODELS.md L20](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L20) · [src/sentriface/api_server.py L659](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L659) · [src/sentriface/cli.py L16,89](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L16) · [src/sentriface/components/diagrams/learning_pipeline_diagram.md L15,124,141,183,190,232,235,289,362,373,444,447](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/learning_pipeline_diagram.md#L15) · [src/sentriface/components/diagrams/pipeline_diagram.md L1,3,22,42,163,177,193,286,343,356,376,379,398,447,457,494,497,519](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/pipeline_diagram.md#L1) · [src/sentriface/components/image_ops.py L18,76,120,125,134](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py#L18) · [src/sentriface/components/onnx_components.py L67–68,81,89,97,183,187](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L67) · [src/sentriface/model_errors.py L85](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_errors.py#L85) · [src/sentriface/model_setup.py L86,94,102](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L86)|
|`mobilefacenet`|2|[models/MODELS.md L15](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L15) · [src/sentriface/model_setup.py L41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L41)|
|`resnet50`|3|[models/MODELS.md L16–17](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L16) · [scripts/acquire_research_models.py L32](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L32) · [src/sentriface/model_setup.py L51,61,69,71](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L51)|
|`research-models`|6|[.github/actions/windows-acceptance/action.yml L105](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml#L105) · [build_release.ps1 L414](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L414) · [installer/SentriFaceEdge.iss L62](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L62) · [src/sentriface/model_provisioning.py L150](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L150) · [tests/test_ci_packaging_acceptance.py L278,288](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L278) · [tests/test_model_provisioning.py L110](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L110)|
|`bundled-models`|9|[FINAL-CORRECTIONS-STATE.md L23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md#L23) · [docs/p14/P14_PACKAGING_LICENSING_DESIGN.md L29,103](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md#L29) · [installer/SentriFaceEdge.iss L62,294–295,319,329–330](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L62) · [scripts/inspect_installed_variant.ps1 L74,81](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L74) · [scripts/rehearse_windows_installer_lifecycle.ps1 L138,152](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1#L138) · [scripts/release_payload.py L35](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L35) · [src/sentriface/model_provisioning.py L37](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L37) · [tests/test_model_provisioning.py L23,32,46,71](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L23) · [tests/test_p14_packaging.py L123](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L123)|
|`sentriface-edge-research-installers`|15|[.github/actions/windows-acceptance/action.yml L41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml#L41) · [LICENSE L22](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/LICENSE#L22) · [build_release.ps1 L33](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L33) · [docs/LICENSING.md L85](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L85) · [docs/RELEASE_PROCESS.md L12,87](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md#L12) · [packaging/release/destinations.json L17](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/destinations.json#L17) · [packaging/release/research-installers/.github/workflows/engineering-acceptance.yml L15](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/engineering-acceptance.yml#L15) · [packaging/release/research-installers/.github/workflows/research-release.yml L32](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml#L32) · [scripts/acquire_research_models.py L84,161](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L84) · [scripts/ci_private_acceptance.py L12](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_private_acceptance.py#L12) · [scripts/release_pipeline.py L40](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L40) · [tests/test_ci_plan.py L66](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L66) · [tests/test_p14_packaging.py L242](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L242) · [tests/test_release_pipeline.py L272](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L272) · [tests/test_research_model_acquisition.py L134–135,150,161](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L134)|
|`research-model-provenance`|6|[scripts/acquire_research_models.py L177,184](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L177) · [scripts/inspect_installed_variant.ps1 L87](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L87) · [scripts/inspect_release_artifacts.py L208](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L208) · [src/sentriface/model_provisioning.py L56,63](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L56) · [tests/test_model_provisioning.py L35,76–77](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L35) · [tests/test_research_model_acquisition.py L57](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L57)|
|`third-party-model-notice`|6|[scripts/acquire_research_models.py L187](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L187) · [scripts/inspect_installed_variant.ps1 L87](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L87) · [scripts/inspect_release_artifacts.py L208](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L208) · [src/sentriface/model_provisioning.py L55](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L55) · [tests/test_model_provisioning.py L34,75](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L34) · [tests/test_research_model_acquisition.py L58](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L58)|
|`acquire_research_models`|7|[build_release.ps1 L417](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L417) · [scripts/acquire_research_models.py Lpath](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py) · [scripts/ci_packaging_scope.py L28,160](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_packaging_scope.py#L28) · [scripts/release_pipeline.py L37](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L37) · [tests/test_ci_plan.py L74](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L74) · [tests/test_p14_packaging.py L120](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L120) · [tests/test_research_model_acquisition.py L7,38,63,97,138,156](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py#L7)|
|`provision_bundled_research_models`|3|[src/sentriface/api_server.py L115,3830](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L115) · [src/sentriface/model_provisioning.py L99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L99) · [tests/test_model_provisioning.py L27,41,103](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py#L27)|
|`researchmodels`|4|[build_release.ps1 L440](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L440) · [installer/SentriFaceEdge.iss L26,54,61](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L26) · [scripts/inspect_installed_variant.ps1 L16,91,98](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L16) · [tests/test_p14_packaging.py L122,229](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py#L122)|
|`myvariant`|2|[build_release.ps1 L435](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L435) · [installer/SentriFaceEdge.iss L13–14,37,269](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L13)|
|`modelcachedir`|1|[build_release.ps1 L20,28–29,417](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L20)|
|`.model-cache`|5|[.github/actions/windows-acceptance/action.yml L104](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml#L104) · [.gitignore L34](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.gitignore#L34) · [build_release.ps1 L20](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L20) · [packaging/README.md L110](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/README.md#L110) · [tests/test_ci_packaging_acceptance.py L281,287](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L281)|
|`commercial-payload`|3|[build_release.ps1 L292,403](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L292) · [scripts/ci_package_windows.ps1 L77,79](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_package_windows.ps1#L77) · [scripts/release_payload.py L11](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L11)|
|`model_payload`|4|[scripts/inspect_installed_variant.ps1 L144](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L144) · [scripts/inspect_release_artifacts.py L85,200,203,206,212,236,264](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L85) · [scripts/release_pipeline.py L943](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L943) · [tests/test_release_pipeline.py L632,673–674](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L632)|
|`research-release`|4|[docs/RELEASE_PROCESS.md L86,88](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md#L86) · [packaging/release/research-installers/.github/workflows/research-release.yml Lpath,21,35](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml) · [scripts/release_pipeline.py L124,870,966](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L124) · [tests/test_release_pipeline.py L254](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L254)|
|`research-prepare`|3|[packaging/release/research-installers/.github/workflows/research-release.yml L66](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml#L66) · [scripts/release_pipeline.py L1129,1181,1191](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1129) · [tests/test_release_pipeline.py L258](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L258)|
|`research-publish`|3|[packaging/release/research-installers/.github/workflows/research-release.yml L80](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml#L80) · [scripts/release_pipeline.py L1129,1181](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L1129) · [tests/test_release_pipeline.py L259](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py#L259)|
|`ci_private_acceptance`|3|[packaging/release/research-installers/.github/workflows/engineering-acceptance.yml L39,46](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/engineering-acceptance.yml#L39) · [scripts/ci_private_acceptance.py Lpath](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_private_acceptance.py) · [tests/test_ci_plan.py L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py#L7)|
|`SENTRIFACE_QA_MODELS`|2|[scripts/m8_record_acceptance.py L1489](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L1489) · [tests/test_issue122_model_errors.py L160,165](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L160)|
|`SENTRIFACE_RELEASE_TEST_DETECTOR`|1|[build_release.ps1 L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L7)|
|`SENTRIFACE_RELEASE_TEST_RECOGNIZER`|1|[build_release.ps1 L8](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L8)|
|`SENTRIFACE_MODEL_DIR`|4|[scripts/windows_packaged_smoke.py L18](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/windows_packaged_smoke.py#L18) · [src/sentriface/paths.py L28](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/paths.py#L28) · [tests/conftest.py L167](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/conftest.py#L167) · [tests/test_paths.py L16](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_paths.py#L16)|
|`5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a`|6|[models/model-usage.json L9](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json#L9) · [packaging/release/research-installers/research-model-permissions.json L8](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L8) · [scripts/acquire_research_models.py L24](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L24) · [scripts/inspect_installed_variant.ps1 L19](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L19) · [scripts/inspect_release_artifacts.py L35](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L35) · [src/sentriface/model_provisioning.py L23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L23)|
|`4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43`|8|[models/calibration-w600k_r50.json L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L7) · [models/calibration.json L7](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L7) · [models/model-usage.json L12](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json#L12) · [packaging/release/research-installers/research-model-permissions.json L19](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L19) · [scripts/acquire_research_models.py L31](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L31) · [scripts/inspect_installed_variant.ps1 L23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L23) · [scripts/inspect_release_artifacts.py L36](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L36) · [src/sentriface/model_provisioning.py L28](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L28)|

## Core-path concordance

This is a location index for brand, family, pin and route. The three broader classes are in the coverage ledger. The classifier deliberately includes some generic route words. The findings identify which uses matter and why.

|Immutable path|Core match lines|Review IDs|
|---|---|---|
|[.github/actions/windows-acceptance/action.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml)|route 27–28,41,100,105|N27|
|[FINAL-CORRECTIONS-STATE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md)|brand 10,23 · family 23 · pin 10,23 · route 23|N37|
|[LICENSE](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/LICENSE)|route 19,22,39|N34|
|[README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/README.md)|family 31|N31|
|[THIRD_PARTY_NOTICES.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/THIRD_PARTY_NOTICES.md)|brand 17–18,20 · route 16|N34|
|[build_release.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1)|route 33,414,416–417,440,460|N19 N21 N22 N38|
|[docs/DEVELOPMENT_MODE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md)|brand 103–104,218–220,334,375,377 · family 59,334 · route 111,229,379|N31 N43 N46|
|[docs/IMPLEMENTATION_PLAN.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/IMPLEMENTATION_PLAN.md)|family 413|N37|
|[docs/ISSUE_115_EXECUTION.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ISSUE_115_EXECUTION.md)|route 103|N37|
|[docs/LICENSING.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md)|brand 90,95–96,98,106,109 · route 81,85,97,112,114|N32 N34|
|[docs/RELEASE_PROCESS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md)|route 12,17,86–88,101,112,123,142|N11 N30 N32|
|[docs/examples/model-onboarding/commercial-license.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/commercial-license.example.json)|brand 2|N31|
|[docs/examples/model-onboarding/research-use.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json)|brand 2–3,5 · route 10|N31|
|[docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md)|family 34|N37|
|[docs/historical/engineering_assessment_prepackaging_branch.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md)|family 32–33,96|N37|
|[docs/p14/P14_PACKAGING_LICENSING_DESIGN.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md)|brand 103,105 · family 105 · route 29,103|N32|
|[docs/p14/P14_RELEASE_ACCEPTANCE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_RELEASE_ACCEPTANCE.md)|route 3,137|N37|
|[docs/p14/SFE3_CONTRACT.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/SFE3_CONTRACT.md)|route 26|N37|
|[frontend/src/SentriFaceApp.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/SentriFaceApp.jsx)|route 237|N17|
|[frontend/src/components/ModelGate.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx)|brand 303,350 · family 393|N02 N03 N16 N42|
|[frontend/src/components/ModelStatusSection.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx)|route 12,88,90–91|N17|
|[frontend/src/utils/activityLog.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/utils/activityLog.js)|route 60,76|N17|
|[installer/SentriFaceEdge.iss](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss)|route 26,54,61–62,80,288,294–296,304,311,314,318–319,321,324,328–330,360–361,374,384|N24 N28 N34|
|[models/MODELS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md)|brand 15–16,19 · family 15–17,20 · route 3,15,18,60–61|N31|
|[models/calibration-w600k_r50.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json)|brand path,2–3,5–6 · family 3 · pin 7|N33|
|[models/calibration.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json)|brand 2–3,5–6 · family 3 · pin 7 · route 5|N33|
|[models/model-usage.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json)|pin 9,12 · route 19|N33|
|[packaging/README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/README.md)|route 110,119|N32 N43|
|[packaging/compliance/approval-register.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/compliance/approval-register.json)|route 4|N35|
|[packaging/release/destinations.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/destinations.json)|route 17|N26|
|[packaging/release/research-installers/.github/workflows/engineering-acceptance.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/engineering-acceptance.yml)|route path,15,29|N25|
|[packaging/release/research-installers/.github/workflows/research-release.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml)|route path,1,21,32,35,51,74|N25|
|[packaging/release/research-installers/research-model-permissions.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json)|brand 7,9–10,18,20–21 · pin 8,19 · route path,2,4|N33|
|[qa-evidence/issue-122-followup/CHAPTERS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/CHAPTERS.md)|brand 220|N37|
|[qa-evidence/issue-122-followup/OPERATION-COVERAGE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/OPERATION-COVERAGE.md)|route 97|N37|
|[qa-evidence/m8/native-qualification.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/native-qualification.md)|route 12|N37|
|[qa-evidence/m8/operation-register.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/operation-register.md)|route 97|N37|
|[scripts/acquire_research_models.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py)|brand 1,20–22,25,27–29,32,36,39–40,181,192 · family 25,32 · pin 23–24,30–31 · route path,1,39,42,84,86,161,164,177,179,184,192,197|N21|
|[scripts/ci_candidate.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_candidate.py)|route 87|N27|
|[scripts/ci_package_windows.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_package_windows.ps1)|route 97|N27|
|[scripts/ci_packaging_scope.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_packaging_scope.py)|route 28,160,164|N27 N45|
|[scripts/ci_private_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_private_acceptance.py)|route 12|N25|
|[scripts/ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_reuse.py)|route 87|N29 N45|
|[scripts/inspect_installed_variant.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1)|brand 17,21,87 · pin 18–19,22–23 · route 16,74,81,87,89,91,98–99|N28|
|[scripts/inspect_release_artifacts.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py)|brand 35–36 · pin 35–36 · route 34,208,211,218,221–222|N23 N28|
|[scripts/m8_record_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py)|brand 1490–1491,1537|N36|
|[scripts/rehearse_windows_installer_lifecycle.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1)|brand 138 · route 4,19–20,86–87,133,137–138,141,144–145,148,152,194,196–197,199–200,218–219|N24 N30|
|[scripts/release_payload.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py)|route 35|N28|
|[scripts/release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py)|route 37–38,40,124,218–220,229,399,808–810,828,831,850,852,859,870,889,895,941,966,993,1042,1194,1200|N25 N26 N29 N34 N35|
|[src/sentriface/api_server.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py)|family 658–659 · route 115,3382,3393,3830,3835–3836|N01 N04 N06 N08 N09 N14 N15 N16 N18 N22 N43|
|[src/sentriface/cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py)|family 16–17,82,89|N05 N12 N15 N46 N47|
|[src/sentriface/components/diagrams/learning_pipeline_diagram.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/learning_pipeline_diagram.md)|family 15,30,33,60,67,72,75,124,141,166,177,183,190,205,232,235,263,289,329,354,362,373,421,427,444,447|N12|
|[src/sentriface/components/diagrams/pipeline_diagram.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/pipeline_diagram.md)|family 1,3,22,42,58,70,102,127,134,163,177,193,242,286,325,338,343,356,366–367,369,376,379,398,429,439,447,457,477,494,497,519|N12|
|[src/sentriface/components/image_ops.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py)|family 18,75–76,120,125,134|N12|
|[src/sentriface/components/onnx_components.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py)|family 35,37–38,40,60,63–64,67–68,81,89,96–97,118,183,187,211,214,233,235,243,245,252–253,281,307,312,316,325,369,371,378,441,456,645|N12 N13|
|[src/sentriface/model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_errors.py)|family 85|N16|
|[src/sentriface/model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py)|brand 21,26,31,129 · family 31 · pin 22–23,27–28 · route 1,19,35,37,54,56,58,62–64,66,89,99,108,119,126–127,130,133,145–146,150,152–153|N22 N23|
|[src/sentriface/model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py)|brand 28–32,38–39,41–43,45,48–49,51–53,55,58–59,61–63,65,68–69,71–73,83–84,86,88,148,331,336,346,348,398 · family 32,40,50–51,60–61,68–71,85–86,93–94,101–102 · route 24,29–31,38,44,48,54,58,64,74,193–194|N01 N03 N04 N05 N06 N18 N20 N44|
|[src/sentriface/ui_static/assets/index-DoDpX1ty.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js)|brand 1 · family 1 · route 1,3|N19|
|[tests/test_auth_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py)|route 126|N01 N02 N03 N16 N17 N18 N19 N42 N36|
|[tests/test_browser_operator_flows.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py)|brand 3936,4060,4062 · route 3936|N36|
|[tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py)|route 278,286–288,299,301|N45 N36|
|[tests/test_ci_plan.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py)|route 66,74|N45 N36|
|[tests/test_issue122_model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py)|brand 96,104,161,165 · route 104|N36|
|[tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py)|brand 195 · route 195–196|N04 N05 N06 N07 N08 N09 N10 N11 N15 N46 N47 N36|
|[tests/test_model_bundle_authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py)|brand 42,168,189,297 · route 42–43,66,76,141,168–169,189–190,207,219,229,286,297–298|N04 N05 N06 N07 N08 N09 N15 N47 N36|
|[tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py)|brand 37,43,76|N36|
|[tests/test_model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py)|brand 36–37,62,67,73–74 · route 23,25,27,32,35,38,41,46,49,51,54,61,66,71,76–77,79,103,108–110|N21 N22 N23 N25 N26 N27 N36|
|[tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py)|brand 12,131,220,234,243,254,256–258,307 · family 254,307 · route 96,104,177,185,203,234–235,283,308|N36|
|[tests/test_onnx_compatibility.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py)|family 49|N12 N13 N14 N36|
|[tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py)|route 116,120,122–124,126–127,133,229,242|N21 N22 N23 N24 N25 N26 N27 N30 N33 N34 N35 N43 N36|
|[tests/test_qa_journey.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py)|route 22|N20 N36 N44|
|[tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py)|route 29,149,240,254,261–262,266,272,279–280,418,489,504,519,592,630,635,638,660,663–664,667–668,679,685,946–947,950,954,958|N21 N22 N23 N25 N26 N27 N28 N29 N31 N32 N33 N34 N35 N37 N38 N39 N40 N41 N45 N36|
|[tests/test_research_model_acquisition.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py)|brand 41,43–44,46,48–49,51–52,68,71,73,75–76,78–79,81–82,91–92,102,105–106,108–109,111–112,114–115,120,127 · route path,7,38,57,63,97,134–135,138,150,156,161|N21 N22 N23 N25 N26 N27 N36|
|[tests/test_support_package.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py)|route 39|N01 N02 N03 N16 N17 N18 N19 N42 N36|
|[tests/test_ui.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py)|family 615–616|N12 N13 N14 N36|

## Reconciliation limits

712 tree rows and 14 separate external or off-tree rows. 16 bounded full file reviews and 696 partial reviews in the tree. Exclusion reasons and next checks are recorded per row. A clean checkout, matching generated assets or a successful historical workflow cannot certify a future exact artifact. The audit did not change source, run project code, install software, collect biometrics, obtain restricted weights or trigger publication.
