# SentriFace Edge | Independent model neutrality and software distribution audit

Owner review • 15 December 2026 UTC • Read-only source assessment • Post-v3 planning only

## 1. Executive summary

**Keep the current recognition engine. Remove supplier selection from new setup and withdraw the restricted distribution machinery in stages.** The engine consumes local files through defined ONNX interfaces. The most consequential coupling sits on either side of inference. The UI decides whether a research pair is selectable from two filenames, a profile string can create an unsupported claim of provider provenance, and release tooling can obtain and package specific weights. The shared application knows how to activate them on first start. These mechanisms are separable from inference.

Two boundaries determine whether this can be done safely.

* **Existing installations depend on exact records.** A text-only edit to a copied calibration or declaration changes its byte digest and invalidates the recorded bundle fingerprint. Even the previous bundle is checked on startup. Freeze those bytes, preserve old readers and change only new guidance and new defaults.
* **A different 512-dimensional recognizer can pass admission while being incompatible with the library.** The runtime swap retains the index. Stored sample and pending vectors carry no independently enforced encoder identity in the paths inspected. A backup can restore those vectors without the model. Preserve current same-file behavior and address this separately before encouraging replacement or shipping another pair.

The public release discipline is substantial. Keep it. Remove one private production and publication path, conditional installer content and active acquisition code after continuity and rights review. Keep both public destinations, exact-byte qualification, migration safeguards, licence and offline controls. No candidate has earned selection.

## 2. Overall assessment

|Question|Assessment|Basis|
|---|---|---|
|Can one application support neutral BYOM?|Yes within declared technical contracts. Commercial already expects operator files. The private design reuses a common executable.|N01–06, N12, N22, N27|
|Is neutrality achieved today?|No. Visible preset selection, provenance generation, shipped legal references, source guidance and a live-in-source acquisition design remain.|N01–04, N19, N21–27, N31–34|
|Is there evidence of restricted Commercial weights?|No such evidence in the audited tree. Commercial packaging intends zero weights. Exact release bytes remain unverified.|N28–30, N38–40|
|Will identical installations need re-enrollment?|There is no technical reason to do so for sanitation if authority and numerical behavior are preserved. This requires parity proof.|N05–15|
|Can every old Research install upgrade automatically?|Unproven. A provisioned authority and a never-launched installation have very different dependencies.|N22–24, N30, N39|

Priority means potential impact on this campaign. A high-priority preservation item is a boundary where a careless change could cause serious harm. It does not imply an observed exploit, licence violation or failed release.

## 3. Exact repository revision and Git tree

Remote `refs/heads/main` returned [41198707d80dd9c66609b264a49402e012b10446](https://github.com/suraj-singh12/sentri-face-edge/commit/41198707d80dd9c66609b264a49402e012b10446). The checkout's HEAD agreed. The [tree](https://github.com/suraj-singh12/sentri-face-edge/tree/41198707d80dd9c66609b264a49402e012b10446) is `55810e331e9eb449f1a481d01cbcf1cd87affa76`. Every audited tracked byte stream matched its blob. The version authority at this commit still says **2.0.0**. Release tooling permits a numeric release branch with a constrained version-file delta. The commit title refers to 3.0.0 qualification. This audit establishes neither the identity nor status of a 3.0.0 binary. [Version](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/_version.py#L3) · [Ref rules](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L71)

## 4. Audit scope, methods and coverage

Seven passes by one auditor covered tree discovery, code flows, distribution, persistence, user exposure, adverse cases and reconciliation. All 712 blobs (29,579,097 bytes) were inspected mechanically, with focused semantic review at consequential interfaces. The ledger deliberately reserves “Fully inspected” for bounded whole-file reviews. **16 full and 696 partial** includes unrelated files only scanned, critical files with selected branches read, generated code and binary samples. Fourteen additional ledger rows cover external or off-tree surfaces. The ledger supplies line inventories and immutable links.

This is static evidence. No application, tests, build, release script, GitHub workflow, installer, actual model or benchmark was run during the audit. Earlier setup activities are excluded from this evidence. Five documented synthetic backup envelopes were authenticated and inspected in memory, without restoring them. OCR covered every tracked PNG and sampled the video. The evidence appendix specifies limits. “Observed” denotes source, bytes or read-only metadata. Consequences are inferences unless directly verified. Proposed tests and policies are prospective.

## 5. Current architecture

|Boundary|Authority and connection|Neutrality consequence|
|---|---|---|
|Host and identity|ui.py → api_server.main → startup policy, instance lock, storage custody, recovery, create_server. CLI has its own entry and authority resolution. SQLCipher store plus local managed files underpin the domain.|Keep installed paths, product identity, locks, licensing, key derivation and failure boundaries.|
|Recognition|contracts.py abstracts FaceDetector, FaceEmbedder and FaceIndex. cli.py assembles concrete runtimes and hardware config. FaceEngine consumes them alongside SQLiteIdentityStore and a synchronized index.|The protocol seam already exists. Concrete factories and validation facts are narrower than the generic service.|
|Domain|Photo review, queue and reference-only operations stage candidates. Final decisions, journal, observation participants, corrections and merges determine identity. Media registry tracks evidence. Graph, World and intelligence views project that history.|Do not treat a new score as authority to rewrite past decisions, evidence, exclusions or relationships.|
|Model authority|Server-owned uploads, four immutable components, active and previous pointer, preparation and operation receipts live on disk outside domain SQLite.|Changing a label in the menu is different from rewriting the authority.|
|Presentation|React AuthGate → ModelGate → RecoveryGate → shell and licensing policy. System details reuses setup. API serves session-injected compiled UI and loopback JSON.|Inspect server DTOs and built assets together. Model setup remains available under its own role and licence rules.|
|Distribution|Python and npm inputs → Vite → Nuitka standalone → Inno → installed inspection, lifecycle, formal release manifest and separately authorized publication.|Weights are a conditional packaging input. Distribution rights require their own evidence.|

The generic layer is the domain, protocol and search machinery. SCRFD geometry, ArcFace-style input, landmark conventions and vector dimension are technical interoperability. A particular file digest, baseline or filename is weight-specific. Menu comparisons and onboarding hints are editorial choices. Prior statements, notices and permission decisions are records. Archive fetching, payload building and private publication are distribution operations. Each layer requires a different disposition.

## 6. Complete model lifecycle

1. **Startup and isolation.** Source launchers select synthetic development by default, with an explicitly admitted source ONNX route. Whole-image/hash simulation can exercise workflow plumbing only. The packaged ONNX path requires OS policy, Python socket guards and loopback service. The server resolves local paths, acquires a single-instance lock, validates managed storage, selects key custody, protects existing data and clears stale work. Linux explicit source custody is separate from the packaged OS vault path. The ordinary server and CLI set model paths beneath their data root. The standalone setup helper also honors the default model-directory override. See N15, N20, N24.
2. **Discovery.** Under the data root, models/.model-authority holds uploads, bundles, active.json and receipts. With no pointer a complete flat quartet can be adopted after verification. Incomplete flat input is not an active bundle. An existing pointer wins over newly copied flat files. The CLI ONNX path requires resolved authority. The server tries to construct the runtime. Engine construction errors enter a setup-only state with development components behind a readiness gate. Earlier authority errors can abort startup. The API permits selected recovery, authentication, backup, licence and setup operations while ordinary operations are blocked. See N08–09 and N15.
3. **Conditional provisioning.** Only the failed ONNX readiness path calls the bundled helper. It checks a sibling directory and active state, verifies expected media or selects existing matching hashes, prepares, executes and logs. The automatic declaration is attributed to installer provisioning. Existing active state is authoritative. This process is independent of authenticated manual selection and acquires nothing over the network at runtime. See N22–23.
4. **Operator intake.** Authenticated model writes require administer. Model endpoints are product-licence exemptions, not anonymous ordinary product operations. Session, origin, user capability and window checks remain relevant. Uploads use role-specific bounded names and server-created opaque IDs, local streaming, free-space and byte limits, server SHA-256, expiry and consumption checks. Component cap is 2,000,000,000 bytes each, calibration 1,000,000. Upload lifetime is 30 minutes, staging cleanup threshold one hour. Original basenames are upload metadata. Canonical names determine bundle contents.
5. **Creation.** UI posts combination ID, upload IDs and declaration details. Server derives the actor and basis, requires responsibility acceptance and passes the choice to the calibration writer. CLI supplies verified paths and checksums. A supplied calibration is bound to the recognizer. Otherwise the writer creates tiers. Bundle staging derives records, checks semantic duplicates, writes a manifest, publishes the directory, makes it read-only and consumes uploads. An existing candidate can be rechecked. Installation here creates a candidate before runtime preparation can fail.
6. **Activation.** Prepare loads the candidate via the CPU factory, verifies usage and calibration and signs short-lived facts. Execute rechecks token and preconditions, builds again, publishes state, swaps recognition components, writes a receipt and synchronizes server state. Rollback targets the retained previous bundle and follows the same machinery. API exclusive gating serializes these operations against ordinary gated requests. Historical pending rows extend beyond a request. See N07–10.
7. **Use.** Load managed BGR images, detect, assess quality, align/crop, encode, search, filter for effective ownership and eligibility, display proposals. Review and finalization commit authoritative records. Changes rebuild derived state. Graph projections, notes, evidence and history do not take identity authority from the model. See N12–14.
8. **Maintenance and recovery.** Repair, uninstall and reinstall must reconnect the same data root. Backup export writes a manifest, encrypted database and registered media. Import checks membership, hashes, versions and integrity, stages restore and reconciles interrupted operations. The server passes engine.reload_after_restore, which reopens the store and rebuilds its index. Reconnecting model provenance requires independent proof. See N11, N24, N30.

## 7. Findings summary and severity distribution

47 independently tracked decisions. High 22, medium 22, low 3. A Remove 5, B Generalize 16, C Preserve for compatibility 10, D Preserve for compliance 3, E Historical only 1, F Investigate further 12. Counts include safeguards and evidence gaps. Severity is prospective impact on rights, continuity or data integrity. Each F entry identifies the missing decision or proof. N01–19 concern the product and data, N20–30 source and distribution, N31–38 documentation, evidence and inputs, N39–41 external verification and N42–47 confirmation, launchers, development routing and measured settings.

## 8. Detailed technical findings

### N01 · A provider catalogue drives setup

**High · B — Generalize · UI**

Four branded research choices and one named commercial option beside two generic options. Notes compare CPU cost and accuracy. The API publishes the catalogue and maps choice IDs to legal basis and calibration. These comparative claims lack a linked deployment evaluation.

**Decision.** Publish three neutral rights choices and a separate technical contract. Decode old request IDs in a narrow compatibility map if still consumed.

**Verify.** Diff status JSON and inspect all choices with old and new clients. No new vendor defaults.

[src/sentriface/model_setup.py L28-106](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L28) · [src/sentriface/api_server.py L637-667,2357-2385](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L637)

### N02 · Filename matching gates research

**High · B — Generalize · UI**

The UI lowercases two basenames and selects a listed pair. Install requires selected. A different basename produces an unsupported-pair message. Renaming a valid file can prevent selection. A matching name supplies no evidence about graph contents, weight origin or rights.

**Decision.** Choose the noncommercial basis independently of filenames. Preserve role, file type, hash, validation and explicit confirmation.

**Verify.** Try the same authorized bytes under unrelated Unicode and mixed-case names. Reject invalid graph bytes even with a familiar name.

[frontend/src/components/ModelGate.jsx L79-99,138-154,224-228,281-322](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L79)

### N03 · Promotional cues in the normal flow

**Medium · A — Remove · UI**

Two prefix hints, recognized-package copy, a named licence card and CLI licensor example. A user can be steered toward particular weights even without a download link.

**Decision.** Replace hints and card copy with role and licence facts. Remove the example from help.

**Verify.** Inspect rendered first setup and replacement, accessibility labels and --help.

[frontend/src/components/ModelGate.jsx L287-309,348-353](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L287) · [src/sentriface/model_setup.py L145-149](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L145)

### N04 · Profile selection can assert unverified provenance

**High · B — Generalize · CAL**

The default writer checks membership in four profile IDs. It binds the actual recognizer hash but does not compare it to a provider inventory. An unrelated accepted pair can receive provider, status and known-model wording. All branches write the same three tier values.

**Decision.** For new defaults record built-in status and actual digest only, including requests via legacy aliases. Preserve supplied valid calibration.

**Verify.** Pair synthetic valid interfaces with misleading filenames and old IDs. Assert no provider claim, identical tiers and preserved old files.

[src/sentriface/model_setup.py L324-372](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L324) · [src/sentriface/api_server.py L2364-2385](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2364) · [src/sentriface/model_bundle.py L218-235](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L218)

### N05 · Baseline method is part of the reader contract

**High · C — Preserve for compatibility · CAL**

sentriface-default and insightface-provider-baseline bypass dataset and FMR requirements. Validation needs both. Digest and tier checks apply throughout. Deleting the legacy exception rejects existing calibrations. This method is not a statistical guarantee or proof of authorship.

**Decision.** Keep the exact legacy reader. Distinguish recorded labels from independently verified evidence. Never relabel historical files.

**Verify.** Replay stored and custom calibrations. Reject wrong hash, missing validation fields, invalid ordering and out-of-range values.

[src/sentriface/model_setup.py L375-430](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L375) · [src/sentriface/cli.py L109-120](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L109)

### N06 · Usage and terms are operational data

**High · C — Preserve for compatibility · CAL**

Exact schema and terms version, actor, acceptance time, conditional licence fields and hashes keyed by canonical filenames are checked. Changing terms constants for copy edits can force renewed acceptance. The declaration is an assertion, not third-party authorization.

**Decision.** Keep v1 and 2026-07-29 readers, three bases, filenames and historical strings. Separate terms changes from neutral wording.

**Verify.** Exercise each basis including legacy auto-provisioned usage and missing evidence fields.

[src/sentriface/model_setup.py L17-26,433-547](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L17) · [src/sentriface/api_server.py L2357-2384](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L2357)

### N07 · Byte fingerprint differs from duplicate identity

**High · C — Preserve for compatibility · STATE**

Canonical compact sorted JSON covers two versions and all component records. Duplicate identity omits accepted_at from parsed usage and excludes its raw record. Rewriting even a note changes component bytes and fingerprint. New default metadata can yield a distinct candidate for the same pair.

**Decision.** Freeze v1 serialization and exact names. Recognize an existing pair separately for display without conflating different declarations or calibration.

**Verify.** Golden fingerprint and duplicate tests with whitespace, timestamp, actor, note, calibration and version deltas.

[src/sentriface/model_bundle.py L27-47,184-266,353-422,536-576,690-695](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L27)

### N08 · Activation and rollback are independent authorities

**High · C — Preserve for compatibility · STATE**

Active and previous references, HMAC preparation, runtime facts, operation UUID and receipts mediate publication and retry. Renaming fields or roots can block startup or invalidate rollback. Prepared tokens are process-local and expire.

**Decision.** Leave the state machine intact. Re-prepare after restart. Preserve receipts and previous bundle identity.

**Verify.** Replay, conflict, expiry, stale target, previous validation, simulated write failure and restart at each boundary.

[src/sentriface/model_activation.py L28-46,135-211,221-348,357-421,427-463](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L28) · [src/sentriface/api_server.py L526-531,1293-1309,2404-2433](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L526)

### N09 · Recovery differs across failure boundaries

**High · F — Investigate further · STATE**

State writes precede runtime swap and receipt. Startup reads previous and active before engine fallback. Status reopens authority after a size and time readiness check. An invalid previous bundle alone can prevent startup. A process interruption can leave a pointer without a commit receipt. Exception compensation is not crash recovery.

**Decision.** Characterize this separately. Design explicit audited reconciliation if needed. Never silently select another model, repair hashes or delete the previous record.

**Verify.** Interrupt after pointer publication and before receipt, damage only previous, alter equal-length bytes, verify status and restart outcomes.

[src/sentriface/model_activation.py L258-304,427-463](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L258) · [src/sentriface/api_server.py L615-646,3788-3810](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L615)

### N10 · No demonstrated vector-space binding

**High · F — Investigate further · SPACE**

Stored float vectors and staged faces lack per-vector recognizer identity. Runtime replacement swaps recognition components and retains the index. 512 dimensions is a shape test. A different valid 512D recognizer can score against old vectors, including after restart. The same concern applies to rollback following new writes.

**Decision.** Freeze the same-model path. Before broader replacement support, gate incompatible transitions and require a validated migration or separate gallery. Do not invent legacy lineage.

**Verify.** Use two unrelated encoders with equal dimension, existing plus pending and restorable rows, switch and rollback. Prove zero cross-space comparisons.

[src/sentriface/engine.py L153-183,2069-2087,2259-2302](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L153) · [src/sentriface/storage/sqlite_migrations.py L43-68,122,280-295](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_migrations.py#L43) · [src/sentriface/storage/sqlite_constants.py L12,49-55](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_constants.py#L12) · [src/sentriface/storage/sqlite_store.py L7673-7750,8075](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_store.py#L7673) · [src/sentriface/model_activation.py L162-211,465-488](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L162)

### N11 · Portable restore cannot establish the embedding origin

**High · F — Investigate further · SPACE**

Manifest carries DB, key identity, media, counts and integrity information. There is no dedicated model pair or calibration authority. Restoring to a different installed recognizer can reconnect valid data to the wrong scoring space. Re-selecting two files alone cannot reconstruct custom thresholds.

**Decision.** Preserve current backup formats and separately retained authorized originals. Plan a versioned authenticated compatibility record for future backups.

**Verify.** Restore supported older and current archives to same, absent, different and unknown model lineage, compare custom thresholds and historical BLOBs.

[src/sentriface/backup_service.py L50-74,799-928,1442-1503,1754-1791,2079-2102,2201-2231](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_service.py#L50) · [src/sentriface/backup_crypto.py L16-25](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_crypto.py#L16) · [docs/RELEASE_PROCESS.md L79-82](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md#L79)

### N12 · Model-family math is the interoperability boundary

**Medium · C — Preserve for compatibility · ENGINE**

CPU sessions, centered letterboxing, two decoder paths, five-point affine alignment or box fallback and normalized outputs. Changing these changes results even with the same files. No provider SDK is needed for these operations.

**Decision.** Keep implementation, names where technically meaningful, and numerical order. Wrap later only for an evidenced adapter need.

**Verify.** Golden tensors, decoded proposals, landmark order, crop pixels, decoded scores, normalized vectors and missing-landmark cases.

[src/sentriface/cli.py L72-99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L72) · [src/sentriface/components/onnx_components.py L13-94,167-248,264-305,371-477,526-576](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L13) · [src/sentriface/components/image_ops.py L18-24,72-93,122-165](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py#L18) · [src/sentriface/contracts.py L44-62](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/contracts.py#L44)

### N13 · Admission is structural

**High · F — Investigate further · ENGINE**

Checks use first input, rank and channel, output count or row shape, last recognizer dimension and CPU provider. No inference in pair validator. Declared interfaces alone do not prove decoder semantics, input dtype, one usable vector, finite norm or safe resource use. A 12-output graph could resemble the simple interface.

**Decision.** Define explicit supported contracts and a bounded probe for future adapters. Characterize legacy graphs before tightening admission.

**Verify.** Wrong rank and dtype, multiple inputs, incompatible sizes, nonfinite or zero outputs, unexpected rows and external tensors. Compare against known valid pairs.

[src/sentriface/components/onnx_components.py L25-32,86-165,235-249,456-465,564-576](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py#L25) · [src/sentriface/model_activation.py L465-488](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L465)

### N14 · Scoring affects more than search

**Medium · C — Preserve for compatibility · ENGINE**

Linear dot product, optional HNSW cosine, eligibility and owner aggregation, duplicate, review, group and presentation thresholds diverge in purpose. Changing a single global cutoff or normalization can affect review groups, reference matching and decisions beyond the apparent label.

**Decision.** Keep all existing operating points and ownership rules. Evaluate each consumer separately for new adapters.

**Verify.** Boundary scores around each tier, ties, reference conflicts, quality exclusions, merges, deleted records and linear fallback.

[src/sentriface/engine.py L524-538,851-857,1596-1602,2069-2087,2259-2302,2329-2338](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py#L524) · [src/sentriface/components/linear_index.py L23-39](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/linear_index.py#L23) · [src/sentriface/components/hnsw_index.py L47-77](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/hnsw_index.py#L47) · [src/sentriface/api_server.py L208,4789-4817](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L208) · [src/sentriface/storage/sqlite_helpers.py L378-443](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_helpers.py#L378)

### N15 · Flat import differs from active authority

**Medium · C — Preserve for compatibility · STATE**

Legacy four-file adoption runs when active.json is absent. Explicit data-root paths supersede ordinary defaults in server and CLI. Changing files in a default model directory does not itself replace an already active immutable bundle.

**Decision.** Keep canonical layout and adoption logic. Explain source CLI versus server activation.

**Verify.** Test complete, empty, partial, invalid, ambiguous and already-active layouts with environment overrides.

[src/sentriface/cli.py L63-119,381-400](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L63) · [src/sentriface/model_bundle.py L305-351](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L305) · [src/sentriface/model_activation.py L427-445](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L427) · [src/sentriface/paths.py L26-31](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/paths.py#L26) · [src/sentriface/api_server.py L3762-3763,3788-3797](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3762)

### N16 · Calibration guidance and UI capabilities diverge

**Medium · B — Generalize · UI**

API and CLI support optional custom calibration. The two-file React install request omits it. Error copy refers to the same package. A fresh recovery can silently use built-in tiers if the owner expected to restore validated settings via this UI.

**Decision.** Clarify defaults and provide a safe existing-calibration selection path for recovery. Retain stable error codes, avoid claiming common packaging is required.

**Verify.** Compare CLI and API custom import to fresh UI setup and recovery. Exercise stale upload and mismatch messages.

[frontend/src/components/ModelGate.jsx L142-152,307-309,378-403](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L142) · [src/sentriface/model_errors.py L47-88,100-136](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_errors.py#L47) · [src/sentriface/api_server.py L245-255,656-664,1836-1858,2376](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L245) · [models/CALIBRATION.md L3-23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/CALIBRATION.md#L3)

### N17 · Research use survives variant retirement

**Medium · B — Generalize · UI**

Global banner and settings use declaration state. Supplier fields and activation labels surface recorded data. The displayed Activated by value comes from usage.authorized_by. Personal use may exceed a particular grant. A declaration actor can differ from the activation actor, especially on rollback.

**Decision.** Keep visible restrictions, rename attribution to Declared by or source from actual receipt, and preserve old event mapping.

**Verify.** Test different declarer and activating admin, automatic records, restricted banner, support redaction and previous-pair flow.

[frontend/src/components/ModelStatusSection.jsx L75-136](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx#L75) · [frontend/src/SentriFaceApp.jsx L48-55,237](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/SentriFaceApp.jsx#L48) · [frontend/src/views/MachineProfilePanel.jsx L122](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/views/MachineProfilePanel.jsx#L122) · [frontend/src/views/AboutSupportPanel.jsx L120-126](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/views/AboutSupportPanel.jsx#L120) · [frontend/src/utils/activityLog.js L60,76](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/utils/activityLog.js#L60) · [src/sentriface/diagnostics.py L473-509](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/diagnostics.py#L473)

### N18 · Review status field scope

**Medium · F — Investigate further · UI**

Model status uses view access for GET and returns ready usage. Candidate controls depend on administer. Usage may contain organization and agreement references. The API representation can expose more declaration detail than the settings summary. Intended audience needs confirmation.

**Decision.** Confirm field policy with owner. If unnecessary, project a minimal role-specific DTO and keep full authority intact.

**Verify.** Check authenticated viewer, technical and administrator responses including support copies. Verify client compatibility before narrowing.

[src/sentriface/api_server.py L322-351,637-666,1353-1355,3376-3393](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L322) · [src/sentriface/model_setup.py L454-475](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L454)

### N19 · Compiled UI carries the same cues

**Medium · A — Remove · UI**

The main chunk contains prefix prompts and the direct licence card. Package names also arrive via status at runtime. A source-only copy edit leaves checked-in launches exposed. Bundle-only scanning misses API-supplied strings.

**Decision.** Regenerate via the pinned frontend build. Check both tracked and packaged resource sets and dynamic responses.

**Verify.** Render current compiled assets with real status fixtures, check for stale chunks and compare release extraction hashes.

[src/sentriface/ui_static/assets/index-DoDpX1ty.js byte 34118,34325,34570,34805,37481,37528](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js) · [frontend/vite.config.js L1-28](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/vite.config.js#L1) · [build_release.ps1 L308-345](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L308)

### N20 · Misleading helper name does not establish acquisition

**Low · C — Preserve for compatibility · LOCAL**

The fetch wrapper dispatches local setup. Sources need a path and digest. A separate ZIP extraction helper has no identified active setup call. Removing the entry point breaks local workflows without retiring the release downloader.

**Decision.** Retain compatibility wrapper and local verification. Clarify help and scope. Assess mounted and remote filesystem policy separately.

**Verify.** Prove local copy succeeds with network denied and URL-only source is refused. Trace wrapper and legacy force behavior.

[scripts/fetch_models.py L1-5](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/fetch_models.py#L1) · [src/sentriface/model_setup.py L110-198,550-635](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L110) · [run.sh L1-137](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.sh#L1) · [run.ps1 L1-150](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.ps1#L1)

### N21 · There is an actual acquisition path

**High · A — Remove · DIST**

Two upstream archives, exact member sizes and SHA-256 pins, cached extraction, provenance and notice generation. Actions-only private context check lives inside acquire. The helper and local Research or Both builds remain usable outside the private workflow approval chain. Hash integrity does not authorize use.

**Decision.** Retire executable acquisition and variant selection as a coordinated change. Retain historical records in governed evidence.

**Verify.** Confirm old switches refuse before network or cache access. Record build egress and test stale cache with inert fixtures.

[scripts/acquire_research_models.py L19-51,82-199](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py#L19) · [build_release.ps1 L18-38,408-420](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L18)

### N22 · Shared application contains automatic Research behavior

**High · A — Remove · DIST**

ONNX setup failure checks for bundled-models next to sys.executable and no active state. It can create or reuse a bundle and activate as system. Discovery is based on presence, not an independently verified edition. A prior installed authority takes precedence. No runtime download is needed.

**Decision.** Remove automatic branch only after legacy continuity is proven. Treat payload-only installations as a separate transition class.

**Verify.** Prove no implicit import on clean install with a decoy sibling directory. Upgrade active, previous, interrupted and never-launched cases.

[src/sentriface/model_provisioning.py L19-155](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L19) · [src/sentriface/api_server.py L115,3828-3839](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L115) · [build_release.ps1 L326-345](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L326)

### N23 · Provisioning trust is narrower than full permission validation

**High · F — Investigate further · DIST**

Notice presence and provenance contract checked. New copies use pinned digests. Existing lookup examines up to 100 bundles for two hashes, independent of usage and calibration. Same bytes can have multiple declarations. A reused bundle is revalidated for runtime but may represent different legal or threshold context. No demonstrated wrong activation in the field.

**Decision.** Do not reuse this lookup for transition or optional packs. Require unique explicit identity, exact grant, notice digest and operator confirmation.

**Verify.** Construct same-pair candidates with different metadata and incomplete notices. Refuse ambiguity and any silently changed basis.

[src/sentriface/model_provisioning.py L47-145](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py#L47) · [src/sentriface/model_bundle.py L424-444](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py#L424) · [scripts/inspect_release_artifacts.py L202-224](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L202)

### N24 · Installer media and user authority are separate

**High · C — Preserve for compatibility · UP**

Commercial quarantines an old sibling payload, removes on completion and attempts restoration after failure. Data root is separate. A never-launched or incomplete Research install may depend on its only copy. Renaming Commercial can also defeat the conditional quarantine.

**Decision.** Preserve AppId, executable and transition safety. Block a destructive transition until a lawful continuity plan exists for every affected user root.

**Verify.** Upgrade and abort with active bundle, per-user inactive and inaccessible roots, old-only media and previous-setup residue. Prove no unauthorized copy or loss.

[installer/SentriFaceEdge.iss L8-18,52-64,267-334,352-386](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L8) · [scripts/rehearse_windows_installer_lifecycle.ps1 L121-162](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1#L121)

### N25 · Private orchestration persists independently

**High · A — Remove · DIST**

Templates call public source at selected commits, check permission records, run dual scope and support private publication or recovery. Removing templates alone cannot disable a deployed workflow or old release ref. Permission and commercial reference checks have distinct purposes.

**Decision.** Owner-inventory and retire live entry points first under separate authorization. Then retire dedicated orchestration, preserve evidence and controlled recovery.

**Verify.** Review deployed revisions, environments, run/resume grants and retained assets. Demonstrate no dispatch capability under retired policy without executing workflows.

[packaging/release/research-installers/.github/workflows/research-release.yml L1-80](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml#L1) · [packaging/release/research-installers/.github/workflows/engineering-acceptance.yml L1-45](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/engineering-acceptance.yml#L1) · [scripts/ci_private_acceptance.py L1-35](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_private_acceptance.py#L1) · [scripts/release_pipeline.py L756-1015,1039-1050,1181-1202](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L756)

### N26 · Configuration couples three destinations

**Medium · B — Generalize · DIST**

Loader requires two public and one private. Commercial commands then filter down to public only. Deleting the private JSON entry alone breaks commercial preflight. Current public publication does not require live private preflight.

**Decision.** Atomically change schema, callers and tests. Require two distinct expected public identities and visibility, reject extras.

**Verify.** Exercise wrong owner, swapped keys, duplicate, absent, private and partial-publication cases in fake service tests.

[packaging/release/destinations.json L1-22](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/destinations.json#L1) · [scripts/release_pipeline.py L34-40,394-402,565-599,729-754,1173-1218](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L34)

### N27 · Variant routing is distributed

**Medium · B — Generalize · DIST**

Dual scope, Research output handling, manifest variant and cleanup persist. Public CI explicitly requests commercial scope. Deleting matching strings can skip native acceptance or strand an unsigned candidate. The planner label alone does not prove private execution.

**Decision.** Collapse new production to a single lane after retirement. Map legacy dual-risk changes to full Commercial lifecycle with separate legacy evidence.

**Verify.** Test scope selection, fail-closed unknown changes, reuse policy, cleanup and candidate manifest checks.

[scripts/ci_packaging_scope.py L15-85,154-222](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_packaging_scope.py#L15) · [scripts/ci_plan.py L46-56,140-164](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_plan.py#L46) · [scripts/ci_package_windows.ps1 L4-99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_package_windows.ps1#L4) · [scripts/ci_candidate.py L16-19,45-105](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_candidate.py#L16) · [scripts/prepare_ci_installer.py L19-74](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/prepare_ci_installer.py#L19) · [.github/actions/windows-acceptance/action.yml L5-45,62-108](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml#L5) · [scripts/write_release_metadata.py L73-80](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/write_release_metadata.py#L73)

### N28 · Present checks do not prove positive input authorization

**High · B — Generalize · GUARD**

Standalone path filters, PE architecture, hashes, payload snapshot and installed listed-file equality coexist with recursive distribution input. Installed verification iterates expected files. Unexpected bytes may already be included in the recorded snapshot. Neither generic nested content nor every extra installed path is proven authorized.

**Decision.** Add independent input policy, recursive inventory, approved transformation attestations and two-way extracted and installed diffs.

**Verify.** Use harmless renamed, nested, generated, overlay, extra and cache fixtures. Refuse unclassified content before staging.

[scripts/inspect_release_artifacts.py L13-38,98-224](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py#L13) · [scripts/release_payload.py L18-86](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py#L18) · [scripts/inspect_installed_variant.ps1 L49-116](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1#L49) · [installer/SentriFaceEdge.iss L52-63](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L52)

### N29 · Commercial checkpoint and dual-public verification are valuable

**High · C — Preserve for compatibility · GUARD**

Exact version, commit, clean provenance, lifecycle, manifest review, staged hashes, state checks and recovery of original bytes. Conflating dual-public publication with dual-variant qualification could remove the wrong controls.

**Decision.** Preserve both public destinations, reviewed digest, source-tag and partial-publish recovery. Bind additional policy evidence before review.

**Verify.** Test stale SHA and run, changed manifests, duplicate names, divergent destination bytes, one-sided failures and exact resume.

[.github/workflows/release.yml L1-134](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/release.yml#L1) · [scripts/release_pipeline.py L57-119,127-203,235-313,601-754,1057-1104](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L57) · [scripts/ci_reuse.py L61-127](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_reuse.py#L61)

### N30 · Automated proof is narrower than compatibility goal

**High · F — Investigate further · UP**

Commercial-only lifecycle expects no active pair and an unlicensed machine. Snapshot excludes uploads and staging. Optional sessions and manual acceptance are distinct. A green automated package report alone cannot demonstrate real populated licensed upgrade, every pending operation or recognition equivalence.

**Decision.** Add separately authorized populated BYOM and legacy acceptance before retiring the dual exercise. Preserve manual exact-candidate testing.

**Verify.** Compare actual pre/post BLOBs, keys by identity, model authority, licence status, recognition and rollback with interrupted cases.

[scripts/rehearse_windows_installer_lifecycle.ps1 L74-115,121-161,185-216](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1#L74) · [scripts/capture_installation_state.py L29-40](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/capture_installation_state.py#L29) · [scripts/compare_installation_snapshots.py L12-72](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/compare_installation_snapshots.py#L12) · [src/sentriface/release_self_test.py L100-138](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/release_self_test.py#L100) · [docs/RELEASE_PROCESS.md L47-82](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md#L47)

### N31 · Guidance includes named paths and pair lists

**Medium · B — Generalize · DOC**

Root README specifies technical families. Linked guidance and examples go further into named packages, paths and supplier choices. The linked journey promotes particular inputs and can confuse a documented re-embedding requirement with automated enforcement.

**Decision.** Keep precise architecture requirements. Replace active examples with neutral placeholders and explicitly describe replacement limits.

**Verify.** Walk every linked path on all platforms, CLI and API. Keep custom calibration instructions.

[models/MODELS.md L3-24,60-82](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md#L3) · [docs/DEVELOPMENT_MODE.md L95-126,211-244,330-389](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L95) · [docs/examples/model-onboarding/research-use.example.json L1-11](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json#L1) · [docs/examples/model-onboarding/commercial-license.example.json L1-13](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/commercial-license.example.json#L1) · [README.md L19-41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/README.md#L19)

### N32 · Operational documentation exposes the parallel route

**Medium · B — Generalize · DOC**

Active private deployment and acquisition guidance coexists with older Both instructions. Current public dispatch specifies Commercial. Stale commands can revive obsolete distribution assumptions. Legal decision history still matters.

**Decision.** Replace actionable guidance after retirement. Clearly label superseded procedures and retain dated permission analysis.

**Verify.** Reconcile guide commands with shipped flags and allowed CI events.

[docs/RELEASE_PROCESS.md L4-19,84-123,142-183](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md#L4) · [packaging/README.md L25,110-119](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/README.md#L25) · [docs/LICENSING.md L81-115](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L81) · [docs/p14/P14_PACKAGING_LICENSING_DESIGN.md L29,101-105](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md#L29)

### N33 · Tracked declarations are evidence-bearing inputs

**Medium · D — Preserve for compliance · LEGAL**

Two baselines share a recognizer digest and thresholds but different notes. A filled usage record binds canonical names. Template statuses are pending. They are not universal defaults or proof of redistribution. Rewriting provenance would misrepresent history.

**Decision.** Establish custody and provenance. Preserve originals and evidence hashes, separate examples and live defaults. Review publication of filled records.

**Verify.** Verify all path consumers and old instructions before any relocation. Check clean setup never adopts these alone.

[models/calibration.json L1-14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json#L1) · [models/calibration-w600k_r50.json L1-14](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json#L1) · [models/model-usage.json L1-20](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json#L1) · [packaging/release/research-installers/research-model-permissions.json L1-28](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json#L1)

### N34 · Legal files themselves cross distribution boundaries

**Medium · D — Preserve for compliance · LEGAL**

Both installers copy LICENSE and notices. Commercial additionally uses EULA. LICENSE names the private channel. Notices link model terms. Historical licence language and mandatory credits need separate decisions. A clean UI does not remove installed text.

**Decision.** Preserve applicable obligations and issued terms. Obtain legal approval for prospective edition-scoped language, remove unnecessary direction to a channel.

**Verify.** Inventory installed documents, source companion, visible setup licence and public assets against reviewed legal matrix.

[LICENSE L18-40](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/LICENSE#L18) · [THIRD_PARTY_NOTICES.md L15-23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/THIRD_PARTY_NOTICES.md#L15) · [EULA.txt L36-41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/EULA.txt#L36) · [installer/SentriFaceEdge.iss L26-30,52-60](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss#L26) · [scripts/release_pipeline.py L132-138](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L132) · [docs/LICENSING.md L81-115](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md#L81)

### N35 · Software redistribution obligations persist

**Medium · D — Preserve for compliance · LEGAL**

Code inventory, native library matching, corresponding source, replacement instructions and owner approvals are independent of model rights. Retiring a model pathway cannot remove LGPL, other dependency, EULA or runtime obligations.

**Decision.** Keep independent gates and hashes. Review new adapters, redistributed source and dependencies again.

**Verify.** Reconcile native DLLs to source and licence texts, component inventory, companion archive, receipts and release approvals.

[scripts/collect_third_party_licenses.py L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/collect_third_party_licenses.py#L1) · [scripts/write_dependency_inventory.py L35-120](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/write_dependency_inventory.py#L35) · [scripts/build_lgpl_companion_source.py L109-271](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/build_lgpl_companion_source.py#L109) · [packaging/lgpl/sources.json L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/sources.json#L1) · [packaging/compliance/approval-register.json L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/compliance/approval-register.json#L1) · [scripts/release_pipeline.py L317-383,1057-1069](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py#L317)

### N36 · QA includes vendor-shaped fixtures

**Low · B — Generalize · LOCAL**

Named local model paths, first branded research option assertion and a Buffalo S skip label for an R50 pair. Browser rollback substitutes the runtime factory. Happy paths encode branding. Stubbed tests do not prove weight equivalence.

**Decision.** Generalize routine fixtures and authorized input manifest. Keep isolated legacy reader fixtures, explicit real-flow evidence and negative tests.

**Verify.** Run neutral synthetic, opt-in authorized same-pair and legacy alias suites separately.

[scripts/m8_record_acceptance.py L1488-1561](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py#L1488) · [tests/test_issue122_model_errors.py L94-106,157-176](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py#L94) · [tests/test_model_onboarding_api.py L58-98](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py#L58) · [tests/test_browser_operator_flows.py L3907-3968](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py#L3907) · [scripts/qa_foundation.py L93-133](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/qa_foundation.py#L93) · [tests/test_model_setup.py L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py#L1)

### N37 · Historical mentions describe specific tests and prior gates

**Low · E — Historical only · DOC**

Dated records and prior design evidence retain technical terms and actual pair references. Editing a historical result would undermine traceability. Historical acceptance cannot establish current release status.

**Decision.** Preserve as historical, label only from the active index. Exclude evidence from shipping by default.

**Verify.** Check historical blob IDs remain stable and public guidance does not route users through old procedures.

[FINAL-CORRECTIONS-STATE.md L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md#L1) · [docs/historical/engineering_assessment_prepackaging_branch.md L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md#L1) · [qa-evidence/issue-122-followup/CHAPTERS.md L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/CHAPTERS.md#L1) · [qa-evidence/m8/native-qualification.md L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/native-qualification.md#L1) · [docs/ISSUE_115_EXECUTION.md L103](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ISSUE_115_EXECUTION.md#L103)

### N38 · Untracked and dependency payloads need independent review

**Medium · F — Investigate further · GUARD**

Ignored models, cache, DAT and build roots are possible inputs. Local Linux ORT dependency contains three very small sample ONNX graphs. Release lock pins versions. Linux dependency data does not establish Windows contents. No named vendor SDK dependency found. Dynamic build tool inputs remain.

**Decision.** Inventory transitive resource origin including wheel data and frontend public files. Exclude unused examples from shipping and pin exact build inputs.

**Verify.** Compare verified Windows wheel and compiler manifests with unpacked exact output including tool downloads.

[.gitignore L16-46](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.gitignore#L16) · [build_release.ps1 L255-283,326-358](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1#L255) · [requirements-release.lock L1-41](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/requirements-release.lock#L1) · [pyproject.toml L1-65](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/pyproject.toml#L1) · [frontend/package-lock.json L1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/package-lock.json#L1) · [frontend/vite.config.js L1-28](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/vite.config.js#L1)

### N39 · Live Research deployment unverified

**High · F — Investigate further · EXTERNAL**

Git read returned 403 and REST metadata returned 404. The templates are visible only as source evidence for this assessment. No conclusion about deployed workflows, permissions, grants, archives or existing owner installs can be drawn from the template.

**Decision.** Obtain owner-reviewed read-only metadata inventory and lawful retention decision before decommissioning.

**Verify.** Attest deployments, disabled execution, retention, credentials scope, rights and continuity with redacted evidence.

Private Research destination · Git and REST access

### N40 · Shipping and administrative evidence incomplete

**High · F — Investigate further · EXTERNAL**

No public release entries returned on either queried repository. Visible Actions metadata includes engineering candidates. No exact approved installer inspected. Neither a clean tree nor a candidate name proves the released contents, private drafts or branch controls.

**Decision.** Obtain approved manifest, exact extracted inventory and deployment attestations through authorized channels after the current release.

**Verify.** Independently reconcile two public listings, hashes, package contents, permissions and consumer guidance.

Source and installer distribution repositories · public metadata and release evidence

### N41 · Candidate grants and suitability remain unestablished

**Medium · F — Investigate further · EXTERNAL**

OpenCV Zoo provides directory-level licence statements. Reference implementation interfaces differ. No accepted AuraFace evidence packet. Commercial use, redistribution scope, dataset history and workload quality remain separate open gates.

**Decision.** Require evidence for each exact file and transformation. Stay BYOM unless the owner separately approves a verified pack.

**Verify.** Review versioned rights dossier and blinded app benchmarks before selection.

Candidate text sources · section 20

### N42 · Confirmation can outlive the file selection

**Medium · B — Generalize · UI**

Without a candidate the form merges new upload fields into existing state. Failure recovery explicitly keeps accepted. The checkbox refers to these files and the selected purpose. An earlier check can remain set for different bytes or a changed use. The operator still initiates submission. This is a declaration clarity risk, not proof of unauthorized use.

**Decision.** Scope confirmation in the active form to basis, relevant rights fields and file digests. Require reconfirmation on change. Keep already issued records and allow identical retry.

**Verify.** Change each input after acceptance, include failed upload, identical retry, different bytes under same name and cancellation. Verify final payload and accessible focus.

[frontend/src/components/ModelGate.jsx L100-136,161-170,291,321](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx#L100)

### N43 · Linux service model path arguments do not match the server

**Medium · B — Generalize · UP**

The service passes --detector-model and --recognizer-model. The sentriface-ui parser has no such switches. The packaged smoke wrapper accepts them for a separate self-test. If used literally with this entry point, the service should fail argument parsing. The firewall assertions do not cover that. The Linux source guide expressly excludes a packaged product target. No active deployment established.

**Decision.** Treat as a conditional packaging correction. Verify supported platforms and installer substitution. If in use align service with data-root authority after preserving old paths, account custody and loopback policy.

**Verify.** Parse the resolved unit against the application parser. Verify real service identity, restart and upgrade on an authorized Linux package. Do not expose self-test flags as ordinary runtime options.

[packaging/linux/sentriface.service L9](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/linux/sentriface.service#L9) · [packaging/README.md L85-94](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/README.md#L85) · [docs/DEVELOPMENT_MODE.md L15-23](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L15) · [pyproject.toml L42](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/pyproject.toml#L42) · [src/sentriface/api_server.py L3762-3798,3906-3948](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py#L3762) · [tests/test_offline_packaging.py L19-26](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py#L19)

### N44 · Flat setup can announce a status that was never activated

**Medium · B — Generalize · LOCAL**

The setup helper writes flat components sequentially, including new usage and default tiers when custom calibration is omitted. It prints ready and research status without reading an active pointer. A pre-existing active bundle can continue serving another pair. Interrupted writes can leave a mixed flat quartet or overwrite custom flat settings. The web bundle path has separate staging.

**Decision.** Distinguish files written from active status. Warn before replacing existing flat metadata and document safe recovery. Keep existing authority precedence and do not autoactivate from CLI.

**Verify.** Exercise same files with a custom flat calibration, existing active and previous pairs, partial writes and retry. Compare actual active identity, messages and metadata.

[src/sentriface/model_setup.py L169-196,214-234,292-324,550-580](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py#L169) · [src/sentriface/model_activation.py L427-463](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py#L427) · [run.sh L128-136](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.sh#L128)

### N45 · Planned dev integration lacks ordinary CI routing in this snapshot

**High · B — Generalize · GUARD**

Push and PR filters name main, release-* and v2-hardening-followups. Planner optimizations, labeled-PR deduplication and landed reuse refer to the last of these. A separate label workflow can still run. Synchronizing this tree onto dev does not bring ordinary dev-target PR CI. Relying on automatic checks or reuse risks omissions or redundant builds.

**Decision.** After release explicitly review dev targeting and protection with the owner. Establish ordinary dev-target checks first. Enable deduplication or reuse only after exact trust parity. Never extend historical one-shot guard pins.

**Verify.** Model dev PR, dev push, feature push, labels, unknown edits, merge group, main and formal release events. Require equivalent gates and one eligible producer. Prove no duplicate packaging for identical eligible inputs.

[.github/workflows/ci.yml L10-22,182-215](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/ci.yml#L10) · [.github/workflows/pr-release-validation.yml L3-17,30-42](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/pr-release-validation.yml#L3) · [scripts/ci_plan.py L19-24,40-57,150-166](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_plan.py#L19) · [scripts/ci_packaging_scope.py L151-155,191-220](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_packaging_scope.py#L151) · [scripts/ci_reuse.py L13-16,91-127](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_reuse.py#L13) · [tests/test_ci_packaging_acceptance.py L26-34](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py#L26)

### N46 · Synthetic development is a distinct embedding space

**Medium · F — Investigate further · SPACE**

Dev uses a normalized seeded hash vector with the same configured dimension and store factory. The source launchers supply the same selected development root across modes. Direct CLI defaults to dev with default_data_dir. Where key custody and admission permit access to the same database, synthetic and real vectors cannot safely be compared. Linux source key separation can instead prevent opening it. No observed mixing in a deployed build.

**Decision.** Require segregated disposable benchmark roots, include runtime type in future lineage and investigate existing dev switching before any automated transition. Never infer synthetic vectors from values.

**Verify.** Exercise cross-mode read and pending transitions under each supported custody scheme. Preserve data on refusal and prove synthetic runs are excluded from parity reports.

[src/sentriface/cli.py L36-56,221-235,380-404,433-451](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L36) · [src/sentriface/components/dev_components.py L10-56](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/dev_components.py#L10) · [run.sh L128-135](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.sh#L128) · [run.ps1 L229-238](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.ps1#L229) · [docs/DEVELOPMENT_MODE.md L15-23,59-63,74-99](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md#L15)

### N47 · CLI profile and effective recognition thresholds can differ

**Medium · B — Generalize · CAL**

Profile emits config values after command-line overrides and returns before engine construction. Actual ONNX construction replaces all three values from the calibration file. A benchmark record based only on profile can describe the wrong operating point. No evidence the running ONNX engine ignores its calibration.

**Decision.** Label profile values as configured or report effective values through the existing verified reader with their provenance. Keep precedence unchanged. Capture the engine configuration in benchmark evidence.

**Verify.** Use custom thresholds different from defaults and command-line values. Compare profile, effective factory result, benchmark settings and API decision boundaries.

[src/sentriface/cli.py L72-82,109-120,388-433,728-745,806-835](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py#L72)

## 9. Shipped application and user-facing exposure

The evidence distinguishes three routes to a user. Checked-in JavaScript contains direct licence wording and filename hints. The authenticated status response injects names, architecture and notes including comparative language, whether or not the current React card renders every property. The installed legal files are additional user-visible content. Status returns at most one candidate when setup is required, with the active-ID exclusion after the listing limit. Verify recovery when several candidates exist and the desired one is older. No general model marketplace or in-app upstream download link was identified. CLI examples and linked developer documents remain public acquisition cues. Production binary inclusion of individual strings has not been verified.

Keep the existing admission gate, step sequence, file rows, role gating, confirmation, retry affordances, System details drawer, persistent warning and keyboard focus return. Replace only affected labels and selection logic. Use technical details as optional supporting text. Proposed copy follows.

|Surface and current cue|Proposed wording or behavior|
|---|---|
|Personal or research|“Non-commercial research. Choose this only if your model terms permit your intended research.” Avoid implying all personal use qualifies.|
|Licensed directly for InsightFace models / another supplier|“Supplier licence” and “Permissive licence”. Collect supplier and reference or licence name as appropriate.|
|Usually starts with det_ / w600k_|“Face finder — Choose a compatible ONNX detector.” “Face matching — Choose a compatible ONNX recognizer.”|
|No contract visible at selection|“This setup supports SCRFD-style detection and 512-value ArcFace-style matching. Both files must work with the same alignment and input settings.” Link only to the local contract.|
|Files recognized / unsupported pair from names|“Both files selected. Check compatibility before activation.” Show actual failure reason after validation.|
|Matching settings automatically|“Using built-in similarity levels. They have no measured error-rate guarantee.” For a verified custom file show its recorded source and applicable digest.|
|Licence confirmation|“I have permission to use these files and process face data for the selected purpose.” Reconfirm after file or basis changes. Never auto-fill entitlement from model names.|
|Check again / activation|“Files checked. Activate this pair?” Show short hashes, declared basis and calibration status. If replacing a different space, stop before confirmation and explain the required migration.|
|Same supported package error|“The settings do not match this recognizer. Choose its original settings file or check the selected recognizer.” Distinguish malformed, missing and expired cases.|
|Replacement and rollback|“Your current pair stays active until the change is confirmed.” Show eligibility of stored vectors before the switch. Keep the existing confirmed rollback action.|
|Activated by / personal-use banner|“Declared by” for usage actor. “Declared for non-commercial research. Use only as permitted by your model licence.” Preserve true supplier and restrictions.|
|Recovery|“Keep your original model files, licence record and matching settings separately. A Safety Copy does not contain them.” Give an owner recovery path for unresolved provenance.|
|CLI and help|“Enter the supplier named in your agreement.” Use role-based local placeholders, local checksums and appropriately scoped licence examples.|

If optional calibration selection changes the approved screen, treat it as a bounded recovery interaction requiring owner approval. No change to visual language, unrelated tabs or operator workflow is needed for the neutral selection work.

## 10. Acquisition and distribution pathways

**Inputs.** Source has no tracked ONNX weight file or recognized model archive. Ignored and generated inputs still matter. Developer-supplied local files, environment overrides, QA configurations, release test session files, package resources, restored caches, compiler downloads and a dedicated archive fetcher have distinct trust boundaries. Generic local setup and its fetch-named wrapper use paths and checksums. The ZIP utility in model_setup has no active caller found. A local path can be on a mounted volume, so the lack of URL fetching is a narrower claim than physical disk locality. QA photo tooling is separate from model acquisition and outside benchmark authorization.

**Alternate delivery.** The setuptools package includes ui_static HTML, PNG and assets by pattern, and supplies four console scripts including model setup (pyproject.toml lines 40–60). A wheel can carry stale guidance even without Inno. Review wheels, source archives and public source snapshots separately. The top-level models directory is outside the declared UI patterns. No wheel or sdist was available to confirm final inclusion. The Linux source guide explicitly excludes a packaged target, although packaging/README.md still describes a service. Treat N43 as a dormant template inconsistency. The macOS entitlement file enables sandbox and server, omits client and still needs signed artifact proof. Neither establishes a second qualified native installer.

**Build.** Public PR and candidate routes invoke Commercial scope. Windows acceptance installs tools, prepares pinned Python requirements, runs tests and locked npm installation, builds static UI and compiles a standalone distribution with the application, SQLCipher, OpenCV, ONNX Runtime and Windows vault backend. Unused OpenCV cascade data is removed. HNSW is excluded in this build. The Windows lock specifies Nuitka 4.1.3, NumPy 1.26.4, ONNX Runtime 1.28.0, opencv-python-headless 4.11.0.86 and sqlcipher3 0.6.2. It does not pin every wheel by hash. Nuitka permits automatic tool downloads. Native smoke, dependency inventory, licence collection, model-free payload snapshot for formal builds, Inno packaging, architecture and installation inspection, checksums and lifecycle evidence follow. An optional pair for session smoke is separate from packaging. A clean Git diff cannot attest every compiler input.

**Private route.** Source includes two private-repository templates. The engineering path takes private permission evidence and a selected checkout. Formal private release checks exact release head, version, private context, permission record and published commercial reference. The latter exports original verified shared bytes, then packaging adds media. Local variant flags also reach the acquisition helper. The cache holds entire upstream archives, potentially more than the two extracted members. Resumption and retries are followed by member size and digest checks. No independent whole-archive authorization was established. The permission lookup itself runs the acquisition module through runpy to read MODELS (scripts/release_pipeline.py lines 808–811, 842–861). It matches each defined filename and digest to an approved entry with intended use and nonempty reviewer, date and evidence. It cannot authenticate the substance of the grant. Removing the code before decoupling this lookup breaks that private check. Use inert reviewed manifests for any successor. Cache purges in the composite action are conditional. A private formal run can retain its installer on the runner. Pip/npm cache settings do not prove model-cache publication. Review actual retention separately.

**Public route.** Formal qualification verifies version and permitted delta, a clean checkout, candidate identity, application, lifecycle, runtime and compliance evidence, then assembles twelve named assets. These include the installer, checksum and provenance, LGPL companion and manifest, compliance and dependency manifests, notices, EULA, notes, sums and release manifest. Notes can come from a version-specific Markdown override. Manual publication uses the approved qualification run and reviewed manifest hash, checks current head and source tag, stages both destinations, publishes the installer destination before the source, and checks final metadata. Keep partial-failure resume and the distinction between an unsigned pilot prerelease and canonical signing. The separate private asset set has three entries. See N25–30.

**CI scope.** The planner handles changed paths, selected shared Python AST contracts, explicit rehearsal changes and unknown inputs. The historical single-transition exception in scripts/ci_packaging_scope.py is pinned to a specific branch and delta. Do not repurpose it. Native evidence reuse checks a single trusted merge, exact tree, environment policy, unchanged qualification inputs, job, artifact, lock and frontend identity. N45 matters for the new branch. The existing Commercial-only lifecycle has populated synthetic data but explicitly lists interrupted installation, failed migration and earlier-release upgrade outside automation (scripts/rehearse_windows_installer_lifecycle.ps1 lines 212–216). Keep these manual gates.

**Retirement order.** After release, map every callable old ref and private workflow, outstanding rights obligations and dependent installations. With separate authorization freeze new restricted acquisitions, dispatch and publication at the service boundary. Preserve issued notices, audit trail and authorized recovery material. Provide lawful continuity for old installations before removing first-start behavior. Make public routing independent of the private destination in one tested change. Remove acquisition code, Research/Both flags, payload generation and active templates together, retaining deliberate transition recognition. Retire residual credentials and caches only through owner-managed retention procedures. Do not delete evidence, user data, history or existing release assets as a sanitation shortcut.

## 11. Dependency and licensing observations

|Object|Evidence and limits|Decision|
|---|---|---|
|Software and code|Repository LICENSE and Commercial EULA define different scopes. Third-party implementation licences remain independent. Python, npm and build declarations show direct use of numerical and runtime libraries. No supplier SDK dependency identified.|Keep product and third-party approvals, validate implementation provenance including copied code or template constants where uncertain.|
|Existing pretrained weights|Historical upstream Python README distinguishes MIT code and non-commercial research pretrained models. Source permission template is pending. No private permission determination is possible.|Retain historical terms. Do not infer personal, commercial, hosting or repackaging rights. Verify exact grant before any continued handling.|
|User-supplied inputs|Operator records the basis, identity and hashes. Local declaration does not authenticate the supplier or dataset chain.|Permit technically compatible, lawfully obtained research use. A Commercial software licence cannot expand model rights.|
|Bundled payload|Embedding a model adds reproduction, transfer, hosting, caching, notices and potential downstream obligations. The existing BYOM EULA describes a weight-free package.|Require distinct approved terms, per-file authority and revocation plan before any future optional pack.|
|Dependencies and companion material|LGPL corresponding-source archives, OpenBLAS and FFmpeg recipes, source checksums, relinking instructions, runtime permissions and third-party notices have their own scope.|Keep native inventory, version matching, notices and same-channel source controls even for model-free delivery.|
|Training data and use|A permissive implementation or model-directory licence does not by itself establish training-data provenance, biometric processing authority, patent clearance or every downstream right.|Obtain dated evidence per exact revision and jurisdiction. Escalate ambiguous terms for legal review. No supplier outreach occurred.|

Do not use vendor-name occurrence as the test for a mandatory credit. Determine which code, weights, accompanying files and historical grants are actually implicated. Preserve existing notices until a competent review establishes a lawful replacement. The commercial approval register records approvals. Legal sufficiency remains unverified. See N33–35 and external references in the evidence file.

## 12. Backward compatibility analysis

Preserve installer AppId `{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}`, executable SentriFaceEdge.exe, installed location discovery, shutdown signaling, downgrade policy, firewall identity and per-user `%LOCALAPPDATA%\SentriFace`. Keep data-root derived keyring account and service, master key and recovery-kit verification, SFE3 canonical signature and key registry, product identifier, machine fingerprint namespace, edition/profile semantics, offline validity and permissions. Model packaging is independent of these identities. No License Manager change is needed. Verify existing supported licences against a controlled issuer-approved fixture. No promise of accepting formats already rejected by this revision.

The operational root is `models/.model-authority`. Preserve upload IDs, kind, expiry, consumed marker, bundle UUID directories, manifest format `sentriface-model-bundle`, format and compatibility version 1, strict key sets, component names and lengths. Flat `detector.onnx`, `recognizer.onnx`, `calibration.json` and `model-usage.json` remain legitimate legacy inputs. Preserve the distinction between an uploaded name and a canonical file. Do not rename directories or regenerate records on upgrade.

The activation pointer v1 binds active ID and fingerprint, previous ID, operation and activation time. The previous bundle is validated on read but the pointer does not carry a separate previous fingerprint. Each bundle is checked against its own manifest. A ten-minute v1 preparation token uses a fresh server secret and includes current/candidate fingerprints, versions, usage, calibration, runtime facts, action and times. A token cannot be relied on across restart. After authentication the execution path may return an existing receipt for matching intent before requiring an unexpired new operation. These are separate from domain operation_journal records. Preserve replay behavior. Filesystem read-only flags and recomputed hashes provide consistency within trusted custody, not independent signatures on all state.

A genuine recognizer change requires its own policy. Preserve the ability to run the installed pair and revert with compatible state. Inventory preexisting rollback pairs that differ by recognizer before enabling any new restriction. If safe continuity cannot be proven, defer that change to owner review. A global block on older libraries or mandatory forced migration would violate the brief.

## 13. Calibration and embedding integrity analysis

**Two different hashes serve different purposes.** The bundle fingerprint is SHA-256 over canonical sorted compact JSON with format_version, compatibility_version and all components. Each component record carries canonical name, byte length and raw SHA-256. It excludes bundle ID, created_by and created_at as top-level fields. The duplicate identity instead includes non-usage component records and parsed usage minus accepted_at. Thus two declarations differing only by timestamp can deduplicate while their potential full fingerprints differ. Changing calibration whitespace changes both. Calibration profile, method, note and provider feed these hashes through file bytes. A request ID such as insightface-commercial can survive as calibration_profile without being required as an advertised option. Preserve the raw value. The method insightface-provider-baseline is an actual reader branch.

**Calibration.** Readers compare recognizer digest and enforce ordered values 0 ≤ possible ≤ likely ≤ strong ≤ 1. Custom validation requires a dataset description and target FMR in (0,1]. The two baseline methods accept absent validation data. Both default writer branches use 0.40, 0.50 and 0.60. The sample JSON schema_version field is distinct from the strict usage schema check. Calibration is recognizer-bound, with no explicit detector, crop or population equivalence proof. Historical claims based on filenames should be described as recorded, with separate review findings if necessary. Never silently overwrite them.

**Pipeline invariants.** OpenCV BGR input becomes RGB float32, centered by 127.5 and divided by 128, contiguous batched CHW. Detector dimensions use static width/height when available or the configured square fallback, typically 640. Centered black padding, rounded scale and INTER_AREA matter. max_image_edge is stored by the detector but detect calls the letterbox path directly. The detector default cutoff is 0.55. Six or nine outputs route to three score/box scales and optional ten-value landmark offsets at strides 8, 16, 32. The center grid repeats twice, size inference favors 640, 512, 480 or 320 squares, then a count-derived side. Proposals are sorted, suppressed at IoU 0.4 and mapped back. Simple output takes a compatible row of corners and score, without that landmark/NMS path. Shape similarity alone is insufficient.

The first five points must match the template order (image-left eye, image-right eye, nose, image-left mouth, image-right mouth). No provider-specific reordering is inferred. A partial affine LMEDS fit maps them to the 112-pixel template, falling back to a box crop if absent or fit fails. Recognition takes the first output, flattens float32 and divides by Euclidean norm, using one for zero norm. A zero vector can therefore survive normalization. Confirm finite values and exact vector length at the future adapter boundary. Keep current math fixed during sanitation. Quality also uses detection confidence, crop size, Laplacian blur and brightness. Quality changes can alter acceptance even when similarity is unchanged.

**Reporting versus application.** The ONNX CLI factory overwrites high, medium and possible values from calibrated strong, likely and possible respectively. The earlier profile command can show uncalibrated configuration (N47). The detector factory relies on its constructor default of 0.55. Existing threshold and detector configuration fields should not be assumed to control every path. Technical debug logs can truthfully identify decoder families. Stable user failure codes and retry actions should remain independent of internal exception text. model_errors.py lines 100–136 classify cause chains and bound redacted technical detail for authorized logs. Preserve this separation.

**Matching.** SQLite schema 38 packs native 32-bit floats. Some writes enforce 512 dimensions. These facts cannot establish common coordinate space. Linear search checks length and uses dot product on normalized vectors. HNSW uses cosine distance converted to score and may fall back to linear. Search expands beyond top-k, resolves eligible owners, groups by person and takes each person's best score. Proof-only samples are excluded from ordinary indexing, with separate duplicate logic. Grouping and proof-only checks use strong or likely thresholds. The engine's strong/ambiguous/unknown decision differs from API presentation, which also has possible and a 0.9999 duplicate boundary. Review every downstream consumer before tuning.

**Independent counterexample.** Two encoders can return unit vectors related by a coordinate permutation. Both pass the dimensional contract, and each preserves within-model dot products. Cross-model dot products can still change arbitrarily. Runtime replacement retains gallery and store. Rebuilding an index from the old floats restores the same problem. There is no demonstrated transform, automatic re-embedding or provenance check bridging those spaces. This is a static consequence. No evidence establishes that a customer library has been mixed.

For a future replacement design, associate generations with recognizer digest, preprocessing/alignment version, output semantics and dimension, normalization and metric. Track detector and calibration digests separately for pipeline reproducibility. Include staged queue/review vectors, references, deleted/restorable and merged samples. Do not infer every old row came from today's active recognizer. Keep unmodified legacy operation, identify uncertain history explicitly and require evidence before moving it across spaces. Shadow-build authorized replacement data, report missing or erased sources, never regenerate prohibited data, verify coverage, then atomically switch matching data and runtime with a rollback generation. This is separate engineering and requires approval.

## 14. Existing installation and backup compatibility matrix

|State|Expected continuity and principal failure|Future proof|
|---|---|---|
|Commercial populated, active BYOM|Same installer identity, original quartet and SFE3. A terms bump can refuse use.|Compare original hashes, licence, key identity, DB BLOBs, matches and startup.|
|Research provisioned|Active copy remains independent of installer payload. Preserve restriction banner.|Remove access to installer-owned copy in isolated test, prove restart and rollback with original data.|
|Research never launched, partial, multiple Windows users|Only installed media may exist. Quarantine and deletion can destroy continuity.|Inventory every affected root. Require rights-cleared transition or hold upgrade. No unauthorized redistribution or forced reselection.|
|Repair, cross-edition upgrade, failure, uninstall/reinstall|Preserve registered paths, data, previous pair and firewall. Handle interrupted quarantine.|Success, cancellation, induced failure, residue, reinstall and downgrade tests using authorized snapshots.|
|Fresh BYOM|Neutral choice plus local files and declaration. No automatic supplier.|Three legal bases, arbitrary names, no network, valid and invalid graph probes.|
|Older named pairs and generic compatible pairs|Same decoder, colors, crop, normalization and tiers. Names cease selecting provider.|Per authorized pair compare old/new tensor and decision corpus. Include research, licensed and permissive routes.|
|Legacy baseline, custom validation, declaration|Read stored bytes, terms and exact hash keys. No new FMR requirement for existing baselines.|Exercise legacy methods, preserved actors, timestamps, conditional fields, hash mismatch and custom thresholds.|
|Flat layout and immutable bundles|Adopt complete legacy input only without active pointer. Respect v1 strictness and duplicate identity.|Verify adoption twice, duplicate, unknown fields, symlinks, incomplete inputs and stale flat files.|
|Active and previous, interrupted activation|Preserve operation IDs, receipts, known target, after-restart recheck.|Repeat, expire, conflict, fault after publish and after swap, restart with missing previous.|
|Pending upload or review|Expired upload can require reselect. Committed candidate should be re-preparable. Review vectors must stay compatible.|Test before and after consumption, cancellation, cleanup, pending review resume and no duplicate writes.|
|Missing, modified or corrupt files|Refuse unsafe use. Missing first setup, changed running pair and corrupt startup authority follow different routes.|Test each component, metadata-only change, equal-size change, malformed pointer and rollback failure. Verify helpful safe refusal.|
|Legacy database-only backup|Keep existing supported local restrictions. Pre-v2 backups are not portable exports.|Test supported historical local restore separately from export refusal.|
|Portable v2, v3, encrypted v1 envelope|Maintain existing integrity, key and schema constraints and blocked-state semantics.|Test authorized old fixtures, valid and rejected restore, media closure, recovery kit, wrong key and post-restore reload.|
|Restore into new neutral installation|Require independently retained compatible model evidence. New names and defaults cannot stand in for custom calibration.|Restore onto empty, identical, changed or unknown runtime. Verify DB, counts, scores, graph and history separately.|
|User changes detector only|Same recognizer may still receive different crops and quality distribution.|Isolate alignment and detection effects. Validate thresholds for the new pipeline before recommendation.|
|User changes recognizer or rolls back after new enrollment|No inferred compatibility from length. Avoid mixed searching, even for same-family models.|Test shadow generation, failed migration, missing originals, rollback with later writes and preserved event history.|

## 15. Alternative target architectures

|Criterion|A · Narrow sanitation|B · Explicit adapters|C · Recognition subsystem refactor|
|---|---|---|---|
|Work|Small UI, moderate release and compatibility work|A plus capability contracts, paired validation and migration policy|Rebuild orchestration, data and index boundaries across features|
|Complexity|Current assembly with a small compatibility decoder|Finite reviewed registry of independent factories|Parallel engines and migration paths during transition|
|Backward compatibility|Strongest if old bytes and routes are frozen|Strong for default legacy adapter if v1 is unmodified|Most opportunities for drift and forced conversions|
|Recognition risk|Low for identical files. Existing replacement gap persists.|Moderate per new pipeline and crop convention|High even before changing weights|
|Performance|Same call path. Extra checks at admission only.|Selection once per activation. Measure each implementation.|New I/O, memory and caching behavior unknown|
|Maintenance|Lowest initially, narrow supported contracts|Better isolation as families multiply|Expensive until all flows and tooling migrate|
|Security|Removes privileged acquisition. Native graph parsing remains.|Bounded static registry, more decoders and operations to review|New trust and concurrency boundaries throughout|
|Licensing|Fewer distribution obligations, retained records|Each implementation and optional pack reviewed independently|No automatic rights improvement|
|Testing|Parity, old states, package and negative egress tests|A plus cross-product compatibility and generation tests|Full product requalification and upgrade permutations|
|Release|One BYOM installer and preserved public proof|Same base plus separately approved optional artifacts|Larger staged migration and rollback matrix|
|Flexibility|Supports current contracts only|New detectors and encoders independently where compatible|Widest theoretical scope with no current demonstrated need|

## 16. Recommended target architecture

**Approve A for neutrality.** Keep the CPU engine and data path intact. Decouple legal basis from technical recognition. Continue accepting compatible locally supplied files regardless of source, including lawfully authorized research files. Use current generic commercial and permissive choices and a neutral research choice. Keep the response structure where feasible. Treat old request IDs as decode-only aliases while needed. Never let aliases synthesize origin or grant rights. A research choice alone cannot make a model fit the engine.

One subtle dependency is the old browser's lookup by two filenames. An alias at POST alone cannot repair that UI when served a new catalogue. Pair backend and compiled assets, verify update and refresh behavior, inventory independent clients, document version negotiation if necessary. Distinguish active old clients from old *data*, which remains supported indefinitely. Do not retain a recommended branded catalogue solely for internal client compatibility.

**Reserve B for demonstrable contract differences.** Use the existing protocol seams. At preparation resolve a fixed built-in detector factory and recognizer factory plus an approved combination of alignment, quality and metric policies. Describe the input/output tensors, range, axes, scaling, landmark order, decoder version, vector contract, memory limits and CPU execution in code-reviewed descriptors. Give v1 exactly its current interpretation. A new pipeline needs versioned, authenticated binding to its descriptor, files and generation. Do not add keys to strict old manifests, download plugins, auto-run supplier code or select a graph from a basename. Separate configuration identity from a claim of rights. Keep one executable. If warranted later, make optional packs data-only, explicitly selected, verified offline, imported through the same staging and confirmation path, and incapable of replacing an active pair silently.

### Positive release authorization design for N21–29 and N38

1. **Preauthorize inputs independently of build output.** Protect a reviewed policy outside the candidate's unilateral control. Bind policy digest, revision, platform, release class, exact paths, content types, lengths, SHA-256, origins, dependency locks including wheel hashes, approved scripts, licence and notice digests, transformations, reviewer scope and expiry. Require a separate signed rights decision for each model hash and derived export covering the intended use, distribution channel, territory, redistribution, cache and retention. BYOM's permitted model list is empty, including sample graphs. No exception by file extension.
2. **Bound ingress.** Materialize only declared blobs in a clean workspace. Separate retrieval from offline compilation. Pin compiler, installer, native libraries, package and tool downloads. Use verified read-only content caches keyed to trust level, inputs and policy, with fresh writable outputs and no untrusted cache promotion. Fail on undeclared reads or fetches. Keep model smoke inputs on a separate authorized volume outside build resources. Inventory frontend public assets, Vite chunks, generated metadata, compiler resources and the entire staged directory before recursion.
3. **Derive output expectations.** Every generated file needs a declared producer, inputs and recipe. Record hashes at each boundary. Validate compiler inclusion reports, expected section/resource maps and source-to-resource membership. Compare deterministic outputs to independent rebuilds. For timestamps or signatures document and compare normalized structure plus raw released hashes. Require separate review for unaccounted deltas. An arbitrary hash generated by the same build cannot authorize itself.
4. **Inspect exact bytes independently.** Enumerate archives by format and content, including nested ZIP, wheels, installer streams, source companions, JS data URLs and packed resources. Inspect PE sections, overlays and embedded resources. Check canonical paths, case aliases, duplicate entries, links, traversal, trailing data and length bounds. Impose depth, entry, compression, time and memory budgets. Block unreadable, encrypted, unknown or over-budget payloads. Compare full extracted and clean installed sets in both directions, segregating documented installer-created files and user state. Preserve upgrade data. Include all release assets and generated notes.
5. **Prove refusal.** A renamed or relocated input violates path or digest policy. A model inside another file alters its parent digest or the declared transformation and child inventory. Known hashes, tensor/ONNX parsing, opaque-size anomalies and restricted-text checks add diagnostic evidence. No string scan can establish the absence of arbitrarily encoded logic or split weights in an authorized compiler output. Treat that residual risk through independent source and transformation review, controlled builders and repeatable comparisons. Refuse opaque unexplained outputs.
6. **Bind publication.** Sign the inspection evidence independently, tie it to the exact candidate, policy, inputs, component inventory, companion and installer digests. Include its digest in a versioned reviewed manifest without circular hashing. Reject stale, missing or substituted evidence before any distribution staging. Require explicit policy for pilot signing status, preserve existing release authorization and verify remote file sets and digests on both public destinations, including resumed runs. Never recompile between acceptance and publication. Protect historical manifests from reinterpretation.

## 17. File-by-file remediation and impact

Use the location index below with section 8. Each ID supplies the operation and a negative or positive check. Each impact group supplies its callers, downstream behavior, persistence, integrity, security, performance, release and rollback constraints. A cited test file is an existing place to extend or check, never evidence that a proposed case passed. A preservation finding means no edit unless explicitly justified. Supporting paths may be downstream checks only.

### UI · N01, N02, N03, N16, N17, N18, N19, N42

**Callers and downstream effects.** ModelGate and settings call status, upload, install and prepare/execute. model_status and MODEL_COMBINATIONS feed React, profile, diagnostics, compiled assets and installed UI.

**Persistence and recovery.** Keep API roles, retry and response schema, explicit acceptance and declaration fields. Preserve previous/current references and restore ability. Remove inferred selection for new input, never rewrite old records.

**Access and integrity.** Session, origin, role, offline, privacy and confirmation checks must survive. Revalidate choice changes before confirmation.

**Accuracy and cost.** No scoring change. Avoid extra model reads per status poll. Compare first setup latency and supported viewport behavior.

**Delivery and rollback.** Regenerate tracked assets only during approved implementation. Inspect shipped HTML, JS and resource hashes. Revert backend and UI together.

**Related existing test surfaces.** [tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py) · [tests/test_issue122_model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py) · [tests/test_browser_operator_flows.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py) · [tests/test_auth_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py) · [tests/test_support_package.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py) · [frontend/tests/model-onboarding.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/model-onboarding.test.mjs) · [frontend/tests/m7-settings-rendered.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/m7-settings-rendered.test.mjs)

### CAL · N04, N05, N06, N47

**Callers and downstream effects.** API install and CLI setup feed install_local_model_bundle, then load_similarity_calibration and require_model_usage_declaration feed runtime factory, grouping, matches and review.

**Persistence and recovery.** Freeze raw files, terms, component IDs and applied thresholds on upgrade, restore and rollback. Separate decoder aliases from new serialization. Supplied custom calibration wins.

**Access and integrity.** Require actual SHA matches, conditional declarations and bounded provenance fields. No fabricated provenance or legal entitlement.

**Accuracy and cost.** Preserve score thresholds and evaluation order bitwise. Compare pair results and no extra per-query hashing.

**Delivery and rollback.** Golden fixtures before release. Roll back writers only after old readers can read new defaults.

**Related existing test surfaces.** [tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py) · [tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py) · [tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py) · [tests/test_model_bundle_authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py)

### STATE · N07, N08, N09, N15

**Callers and downstream effects.** API startup, model operations and CLI call bundle authority and activation. Runtime factory, engine and recovery consumers depend on the result.

**Persistence and recovery.** Preserve flat adoption, v1 layout, identity, active/previous chain, receipt replay and timestamps. Portable backups cannot reconstruct the model directory.

**Access and integrity.** Retain server-owned paths, locks, HMAC, expiry, exclusive publication, strict shape and fingerprint refusal. Prove recovery after interruption.

**Accuracy and cost.** Same runtime and data must yield identical rankings. Preserve bounded startup I/O, measure rehash cost.

**Delivery and rollback.** Prove both directions of reader compatibility before allowing new writes. Preserve an exact installer and complete original authority.

**Related existing test surfaces.** [tests/test_model_bundle_authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py) · [tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py) · [tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py) · [tests/test_installation_state.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py)

### SPACE · N10, N11, N46

**Callers and downstream effects.** Activation, startup, restore and review resume connect engine, store, pending faces and derived indexes. Corrections, reference ownership and gallery reads consume them.

**Persistence and recovery.** Same-pair sanitation needs no DB change. New lineage or migration requires its own versioned DB and backup design. Retain old generations and unknown status.

**Access and integrity.** Authenticate any future lineage record. Prevent mixed spaces and partial generation swaps. Never derive authoritative identity from recognition.

**Accuracy and cost.** Silent accuracy loss is plausible even at equal dimension. Measure full gallery rebuild, peak memory and query scaling.

**Delivery and rollback.** Hold incompatible transitions for separate approval. Roll back data generation and runtime together. Never downgrade an unreadable schema.

**Related existing test surfaces.** [tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py) · [tests/test_storage.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py) · [tests/test_storage_upgrade_recovery.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py) · [tests/test_backup_service.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py) · [tests/test_backup_crypto.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py) · [tests/test_backup_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py) · [tests/test_recognition_references.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py) · [tests/test_init_workflow.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py) · [tests/test_queue_regrouping.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py)

### ENGINE · N12, N13, N14

**Callers and downstream effects.** CLI factories instantiate detector, embedder, quality evaluator and index. FaceEngine feeds People, review, queue, reference, grouping and API classifications.

**Persistence and recovery.** Keep the existing 512D path, staging, crop, thresholds and database BLOB semantics. Add any adapter contract only in an explicitly versioned later design.

**Access and integrity.** Preserve CPU-only loading and bounded inputs. Treat uploaded graphs as untrusted local data and keep dependency trust separate.

**Accuracy and cost.** High accuracy risk from even minor numerical edits. No arithmetic change justified for sanitation. Benchmark per-stage latency and memory.

**Delivery and rollback.** Keep dependency versions fixed for parity. Retain prior engine for reversible controlled comparisons.

**Related existing test surfaces.** [tests/test_onnx_compatibility.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py) · [tests/test_engine.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py) · [tests/test_recognition_lifecycle_filter.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_lifecycle_filter.py) · [tests/test_recognition_references.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py) · [tests/test_init_workflow.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py) · [tests/test_ui.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py)

### LOCAL · N20, N36, N44

**Callers and downstream effects.** Source launchers and QA harness call the local CLI, checksums, admission and test factories. Developer documentation and test CI consume their contracts.

**Persistence and recovery.** Preserve invocation compatibility, opt-in paths, custom calibration and separately held originals. Test fresh and existing roots.

**Access and integrity.** Keep evidence private, fixtures synthetic by default and public CI free of restricted downloads. Do not accept untrusted remote inputs.

**Accuracy and cost.** No production math cost. Keep real smoke distinct from simulation.

**Delivery and rollback.** No new shipping inputs. Restore previous tooling against isolated inputs only if approved.

**Related existing test surfaces.** [tests/test_source_launcher.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py) · [tests/test_cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py) · [tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py) · [tests/test_issue122_model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py) · [tests/test_qa_foundation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py) · [tests/test_qa_journey.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py)

### DIST · N21, N22, N23, N25, N26, N27

**Callers and downstream effects.** Workflow plans, composite action, PowerShell build, Inno and release commands form one caller chain. First-start provisioning then calls bundle and activation services.

**Persistence and recovery.** Retire new restricted production while retaining old authority, quarantine, declarations, backup recovery and evidence readers. Historical manifests stay unmodified.

**Access and integrity.** Replace private gates only after withdrawal. No fallback to weaker authorization or local automatic acquisition.

**Accuracy and cost.** No inference changes. Removing extra packaging can save native runs. Keep sufficient real-model acceptance.

**Delivery and rollback.** Feature removal must be coordinated across source and deployed workflows. Roll back to a verified BYOM candidate or halt, never auto-resume a rights-sensitive channel.

**Related existing test surfaces.** [tests/test_research_model_acquisition.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py) · [tests/test_model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py) · [tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py) · [tests/test_ci_plan.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py) · [tests/test_ci_installer.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py) · [tests/test_ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py) · [tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py) · [tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py)

### UP · N24, N30, N43

**Callers and downstream effects.** Setup and repair invoke shutdown, media quarantine, firewall, app startup and state comparisons. Per-user key, licence and backup consumers outlive the installer.

**Persistence and recovery.** Preserve AppId, executable, data root, model authority, registry, key custody and SFE3. Never rely on a Safety Copy to recreate model files.

**Access and integrity.** Block unsafe cleanup, preserve failure restoration and downgrade checks, test multiple users and interrupted repair.

**Accuracy and cost.** No expected numerical change. Compare startup and time to verify existing large files.

**Delivery and rollback.** Require exact Windows lifecycle proof. Roll back only through supported installer and paired state, preserve data first.

**Related existing test surfaces.** [tests/test_installation_fixture.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_fixture.py) · [tests/test_installation_state.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py) · [tests/test_release_self_test.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py) · [tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py) · [tests/test_p14_licensing.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py) · [tests/test_offline_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py)

### GUARD · N28, N29, N38, N45

**Callers and downstream effects.** Dependency acquisition, compiler, resource collector, manifest generator, installed inspector and publisher feed qualification and recovery.

**Persistence and recovery.** Maintain historical manifest readers, preserve data and prior installer evidence, never sweep deployed user directories as build inputs.

**Access and integrity.** Require independent policy authorization, input and output hashes, recursive classification, reviewed digest and two-target checks.

**Accuracy and cost.** Zero query-time overhead. Measure build cost and reuse only verified immutable outputs.

**Delivery and rollback.** New policy must run before upload. Retain public checkpoint, resume and exact-byte verification. Halt on policy gaps.

**Related existing test surfaces.** [tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py) · [tests/test_ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py) · [tests/test_ci_installer.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py) · [tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py) · [tests/test_offline_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py) · [tests/test_release_self_test.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py)

### DOC · N31, N32, N37

**Callers and downstream effects.** Readme, operator guide, examples, QA recipes and release instructions direct user and administrator actions. Design and historical references have different audiences.

**Persistence and recovery.** No persisted data mutation. Keep exact compatibility and separate restoration instructions. Label superseded procedures.

**Access and integrity.** Prevent directions to restricted weights. Retain actual attribution, legal review and historical hashes.

**Accuracy and cost.** No runtime cost. Avoid informal performance promises or unvalidated tiers.

**Delivery and rollback.** Review linked material and release notes together. Recover prior evidence by immutable reference.

**Related existing test surfaces.** [tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py) · [tests/test_cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py) · [tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py)

### LEGAL · N33, N34, N35

**Callers and downstream effects.** Legal review, packaging, notice collector and compliance gate feed installer terms, installed documents, public release and source companion.

**Persistence and recovery.** Protect issued licence history and provenance. No terms-version or customer entitlement change implied. Preserve historical backup records.

**Access and integrity.** Evidence must cover exact artifacts and use scopes. Maintain access control for declarations and private proof.

**Accuracy and cost.** No math or query cost. New model rights are independent of performance.

**Delivery and rollback.** Block affected publication pending authorized signoff. Retain evidence even after withdrawal.

**Related existing test surfaces.** [tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py) · [tests/test_p14_licensing.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py) · [tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py)

### EXTERNAL · N39, N40, N41

**Callers and downstream effects.** External administrators and rights holders govern evidence. CI and installer consumers depend on the authenticated release and support policy.

**Persistence and recovery.** Inventory existing installs and independent backups before any withdrawal. No new model or metadata is authorized by this review.

**Access and integrity.** Access gaps are unknowns, never affirmative permission. Require redacted owner evidence.

**Accuracy and cost.** No measured performance claim. No benchmark authorization inferred.

**Delivery and rollback.** Hold only the proposed future decision until verified. No changes to current release.

**Related existing test surfaces.** [tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py) · [tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py)

### Path index

Apply only each referenced decision at its cited location. Additional context rows identify consumers and supporting evidence. Test-only paths are listed above or in the coverage ledger. Generated chunks must follow the source change. Do not hand-edit hashed bundles.

|File|Decision or check|Role|
|---|---|---|
|[.github/actions/windows-acceptance/action.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/actions/windows-acceptance/action.yml)|N27|Cited location|
|[.github/workflows/ci.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/ci.yml)|N27, N29, N45|Cited location|
|[.github/workflows/pr-release-validation.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/pr-release-validation.yml)|N27, N29, N45|Cited location|
|[.github/workflows/release-candidates.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/release-candidates.yml)|N27, N29|Consumer or supporting check|
|[.github/workflows/release.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.github/workflows/release.yml)|N29|Cited location|
|[.gitignore](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/.gitignore)|N38|Cited location|
|[AGENTS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/AGENTS.md)|N20, N24|Consumer or supporting check|
|[CHANGELOG.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/CHANGELOG.md)|N37|Consumer or supporting check|
|[EULA.txt](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/EULA.txt)|N34|Cited location|
|[FINAL-CORRECTIONS-STATE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/FINAL-CORRECTIONS-STATE.md)|N37|Cited location|
|[LICENSE](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/LICENSE)|N34|Cited location|
|[PRIVACY.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/PRIVACY.md)|N31|Consumer or supporting check|
|[README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/README.md)|N31|Cited location|
|[SECURITY.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/SECURITY.md)|N20, N24|Consumer or supporting check|
|[THIRD_PARTY_NOTICES.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/THIRD_PARTY_NOTICES.md)|N34|Cited location|
|[build_release.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/build_release.ps1)|N19, N21, N22, N38|Cited location|
|[docs/AGENT_HANDOFF.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/AGENT_HANDOFF.md)|N37|Consumer or supporting check|
|[docs/ARCHITECTURE_EXPLANATION.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ARCHITECTURE_EXPLANATION.md)|N20, N24|Consumer or supporting check|
|[docs/ARCHITECTURE_STATE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ARCHITECTURE_STATE.md)|N10, N14|Consumer or supporting check|
|[docs/DEVELOPMENT_MODE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DEVELOPMENT_MODE.md)|N31, N43, N46|Cited location|
|[docs/DOMAIN_MODEL.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/DOMAIN_MODEL.md)|N20, N24|Consumer or supporting check|
|[docs/FEATURES_BY_TAB.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/FEATURES_BY_TAB.md)|N17|Consumer or supporting check|
|[docs/IMPLEMENTATION_PLAN.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/IMPLEMENTATION_PLAN.md)|N37|Consumer or supporting check|
|[docs/ISSUE_115_EXECUTION.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/ISSUE_115_EXECUTION.md)|N37|Cited location|
|[docs/LICENSING.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/LICENSING.md)|N32, N34|Cited location|
|[docs/PROJECT_OVERVIEW.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/PROJECT_OVERVIEW.md)|N20, N24|Consumer or supporting check|
|[docs/README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/README.md)|N31, N32|Consumer or supporting check|
|[docs/RELEASE_PROCESS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/RELEASE_PROCESS.md)|N11, N30, N32|Cited location|
|[docs/UI_UX_DESIGN.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/UI_UX_DESIGN.md)|N17|Consumer or supporting check|
|[docs/examples/model-onboarding/README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/README.md)|N31|Consumer or supporting check|
|[docs/examples/model-onboarding/calibration-thresholds.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/calibration-thresholds.example.json)|N31|Consumer or supporting check|
|[docs/examples/model-onboarding/commercial-license.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/commercial-license.example.json)|N31|Cited location|
|[docs/examples/model-onboarding/permissive-license.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/permissive-license.example.json)|N31|Consumer or supporting check|
|[docs/examples/model-onboarding/research-use.example.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/examples/model-onboarding/research-use.example.json)|N31|Cited location|
|[docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/handoff/SENTRIFACE_PROJECT_HANDOFF.md)|N37|Consumer or supporting check|
|[docs/historical/engineering_assessment_prepackaging_branch.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/historical/engineering_assessment_prepackaging_branch.md)|N37|Cited location|
|[docs/p14/P14_PACKAGING_LICENSING_DESIGN.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_PACKAGING_LICENSING_DESIGN.md)|N32|Cited location|
|[docs/p14/P14_RELEASE_ACCEPTANCE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/P14_RELEASE_ACCEPTANCE.md)|N37|Consumer or supporting check|
|[docs/p14/SFE3_CONTRACT.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/docs/p14/SFE3_CONTRACT.md)|N37|Consumer or supporting check|
|[frontend/package-lock.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/package-lock.json)|N38|Cited location|
|[frontend/package.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/package.json)|N35, N38|Consumer or supporting check|
|[frontend/src/SentriFaceApp.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/SentriFaceApp.jsx)|N17|Cited location|
|[frontend/src/components/ModelGate.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelGate.jsx)|N02, N03, N16, N42|Cited location|
|[frontend/src/components/ModelStatusSection.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/components/ModelStatusSection.jsx)|N17|Cited location|
|[frontend/src/sentriface-interface.css](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/sentriface-interface.css)|N17, N19|Consumer or supporting check|
|[frontend/src/shell.css](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/shell.css)|N17, N19|Consumer or supporting check|
|[frontend/src/utils.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/utils.js)|N10, N14|Consumer or supporting check|
|[frontend/src/utils/activityLog.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/utils/activityLog.js)|N17|Cited location|
|[frontend/src/views/AboutSupportPanel.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/views/AboutSupportPanel.jsx)|N17|Cited location|
|[frontend/src/views/MachineProfilePanel.jsx](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/src/views/MachineProfilePanel.jsx)|N17|Cited location|
|[frontend/tests/issue122-faces-states.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/issue122-faces-states.test.mjs)|N17, N19|Consumer or supporting check|
|[frontend/tests/m7-settings-rendered.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/m7-settings-rendered.test.mjs)|N17, N19|Consumer or supporting check|
|[frontend/tests/match-language.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/match-language.test.mjs)|N14, N47|Consumer or supporting check|
|[frontend/tests/model-onboarding.test.mjs](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/tests/model-onboarding.test.mjs)|N02, N16, N42|Consumer or supporting check|
|[frontend/vite.config.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/frontend/vite.config.js)|N19, N38|Cited location|
|[installer/SentriFaceEdge.iss](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/installer/SentriFaceEdge.iss)|N24, N28, N34|Cited location|
|[models/CALIBRATION.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/CALIBRATION.md)|N16|Cited location|
|[models/MODELS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/MODELS.md)|N31|Cited location|
|[models/calibration-w600k_r50.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration-w600k_r50.json)|N33|Cited location|
|[models/calibration.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/calibration.json)|N33|Cited location|
|[models/model-usage.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/models/model-usage.json)|N33|Cited location|
|[packaging/README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/README.md)|N32, N43|Cited location|
|[packaging/compliance/approval-register.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/compliance/approval-register.json)|N35|Cited location|
|[packaging/lgpl/REPLACEMENT.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/REPLACEMENT.md)|N35|Consumer or supporting check|
|[packaging/lgpl/ffmpeg-plugin/Dockerfile](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/ffmpeg-plugin/Dockerfile)|N35|Consumer or supporting check|
|[packaging/lgpl/ffmpeg-plugin/rebuild.sh](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/ffmpeg-plugin/rebuild.sh)|N35|Consumer or supporting check|
|[packaging/lgpl/openblas/rebuild.sh](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/openblas/rebuild.sh)|N35|Consumer or supporting check|
|[packaging/lgpl/sources.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/lgpl/sources.json)|N35|Cited location|
|[packaging/linux/sentriface.service](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/linux/sentriface.service)|N43|Cited location|
|[packaging/macos/SentriFace.entitlements](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/macos/SentriFace.entitlements)|N24|Consumer or supporting check|
|[packaging/release/destinations.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/destinations.json)|N26|Cited location|
|[packaging/release/research-installers/.github/workflows/engineering-acceptance.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/engineering-acceptance.yml)|N25|Cited location|
|[packaging/release/research-installers/.github/workflows/research-release.yml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/.github/workflows/research-release.yml)|N25|Cited location|
|[packaging/release/research-installers/research-model-permissions.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/release/research-installers/research-model-permissions.json)|N33|Cited location|
|[packaging/windows/Install-OfflinePolicy.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/windows/Install-OfflinePolicy.ps1)|N24, N30|Consumer or supporting check|
|[packaging/windows/Remove-OfflinePolicy.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/packaging/windows/Remove-OfflinePolicy.ps1)|N24, N30|Consumer or supporting check|
|[pyproject.toml](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/pyproject.toml)|N19, N38, N43|Cited location|
|[qa-evidence/FINAL-CORRECTIONS-REVIEW.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/FINAL-CORRECTIONS-REVIEW.md)|N37|Consumer or supporting check|
|[qa-evidence/FINISHING-REVIEW.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/FINISHING-REVIEW.md)|N37|Consumer or supporting check|
|[qa-evidence/FOLLOWUP-123-REVIEW.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/FOLLOWUP-123-REVIEW.md)|N37|Consumer or supporting check|
|[qa-evidence/PASS1-REVIEW.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/PASS1-REVIEW.md)|N37|Consumer or supporting check|
|[qa-evidence/issue-122-followup/CHAPTERS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/CHAPTERS.md)|N37|Cited location|
|[qa-evidence/issue-122-followup/OPERATION-COVERAGE.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/OPERATION-COVERAGE.md)|N37|Consumer or supporting check|
|[qa-evidence/issue-122-followup/REQUIREMENTS.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-122-followup/REQUIREMENTS.md)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-d3d4-acceptance/raw/after/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-d3d4-acceptance/raw/after/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-d3d4-acceptance/raw/before/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-d3d4-acceptance/raw/before/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-d3d4-acceptance/raw/preliminary/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-d3d4-acceptance/raw/preliminary/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-d3d4-qualification/qa-evidence/issue-125-performance/audit.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-d3d4-qualification/qa-evidence/issue-125-performance/audit.py)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-d3d4-qualification/raw/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-d3d4-qualification/raw/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-performance/raw/after/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-performance/raw/after/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-performance/raw/before/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-performance/raw/before/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-performance/reconciliation/raw/after/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-performance/reconciliation/raw/after/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/issue-127-performance/reconciliation/raw/before/environment.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/issue-127-performance/reconciliation/raw/before/environment.json)|N37|Consumer or supporting check|
|[qa-evidence/m8/downloads.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/downloads.md)|N37|Consumer or supporting check|
|[qa-evidence/m8/native-qualification.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/native-qualification.md)|N37|Cited location|
|[qa-evidence/m8/operation-register.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/qa-evidence/m8/operation-register.md)|N37|Consumer or supporting check|
|[requirements-index.txt](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/requirements-index.txt)|N35, N38|Consumer or supporting check|
|[requirements-release.lock](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/requirements-release.lock)|N38|Cited location|
|[requirements-runtime.txt](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/requirements-runtime.txt)|N35, N38|Consumer or supporting check|
|[requirements-test.txt](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/requirements-test.txt)|N35, N38|Consumer or supporting check|
|[run.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.ps1)|N20, N46|Cited location|
|[run.sh](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/run.sh)|N20, N44, N46|Cited location|
|[scripts/acquire_research_models.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/acquire_research_models.py)|N21|Cited location|
|[scripts/build_lgpl_companion_source.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/build_lgpl_companion_source.py)|N35|Cited location|
|[scripts/capture_installation_state.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/capture_installation_state.py)|N30|Cited location|
|[scripts/ci_candidate.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_candidate.py)|N27|Cited location|
|[scripts/ci_package_windows.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_package_windows.ps1)|N27|Cited location|
|[scripts/ci_packaging_scope.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_packaging_scope.py)|N27, N45|Cited location|
|[scripts/ci_plan.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_plan.py)|N27, N45|Cited location|
|[scripts/ci_private_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_private_acceptance.py)|N25|Cited location|
|[scripts/ci_report.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_report.py)|N27, N29|Consumer or supporting check|
|[scripts/ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/ci_reuse.py)|N29, N45|Cited location|
|[scripts/collect_third_party_licenses.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/collect_third_party_licenses.py)|N35|Cited location|
|[scripts/compare_installation_snapshots.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/compare_installation_snapshots.py)|N30|Cited location|
|[scripts/fetch_marvel_photos.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/fetch_marvel_photos.py)|N36|Consumer or supporting check|
|[scripts/fetch_models.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/fetch_models.py)|N20|Cited location|
|[scripts/inspect_installed_variant.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_installed_variant.ps1)|N28|Cited location|
|[scripts/inspect_release_artifacts.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/inspect_release_artifacts.py)|N23, N28|Cited location|
|[scripts/issue122_corrections_master.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/issue122_corrections_master.py)|N36|Consumer or supporting check|
|[scripts/issue123_followup_master.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/issue123_followup_master.py)|N36|Consumer or supporting check|
|[scripts/m8_finishing_master.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_finishing_master.py)|N36|Consumer or supporting check|
|[scripts/m8_pass1_review_index.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_pass1_review_index.py)|N36|Consumer or supporting check|
|[scripts/m8_record_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/m8_record_acceptance.py)|N36|Cited location|
|[scripts/prepare_ci_installer.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/prepare_ci_installer.py)|N27|Cited location|
|[scripts/qa_browser.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/qa_browser.py)|N20, N36|Consumer or supporting check|
|[scripts/qa_foundation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/qa_foundation.py)|N36|Cited location|
|[scripts/rehearse_windows_installer_lifecycle.ps1](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/rehearse_windows_installer_lifecycle.ps1)|N24, N30|Cited location|
|[scripts/release_payload.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_payload.py)|N28|Cited location|
|[scripts/release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/release_pipeline.py)|N25, N26, N29, N34, N35|Cited location|
|[scripts/smoke_installed_package.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/smoke_installed_package.py)|N30|Consumer or supporting check|
|[scripts/verify_release_lock.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/verify_release_lock.py)|N35, N38|Consumer or supporting check|
|[scripts/windows_packaged_smoke.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/windows_packaged_smoke.py)|N20, N36|Consumer or supporting check|
|[scripts/write_dependency_inventory.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/write_dependency_inventory.py)|N35|Cited location|
|[scripts/write_release_metadata.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/scripts/write_release_metadata.py)|N27|Cited location|
|[src/sentriface/_version.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/_version.py)|N29|Consumer or supporting check|
|[src/sentriface/api_server.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/api_server.py)|N01, N04, N06, N08, N09, N14, N15, N16, N18, N22, N43|Cited location|
|[src/sentriface/backup_crypto.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_crypto.py)|N11|Cited location|
|[src/sentriface/backup_proof.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_proof.py)|N10, N11|Consumer or supporting check|
|[src/sentriface/backup_service.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/backup_service.py)|N11|Cited location|
|[src/sentriface/cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/cli.py)|N05, N12, N15, N46, N47|Cited location|
|[src/sentriface/components/dev_components.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/dev_components.py)|N12, N14, N46|Cited location|
|[src/sentriface/components/diagrams/learning_pipeline_diagram.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/learning_pipeline_diagram.md)|N12|Consumer or supporting check|
|[src/sentriface/components/diagrams/pipeline_diagram.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/diagrams/pipeline_diagram.md)|N12|Consumer or supporting check|
|[src/sentriface/components/hnsw_index.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/hnsw_index.py)|N14|Cited location|
|[src/sentriface/components/image_ops.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/image_ops.py)|N12|Cited location|
|[src/sentriface/components/linear_index.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/linear_index.py)|N14|Cited location|
|[src/sentriface/components/onnx_components.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/onnx_components.py)|N12, N13|Cited location|
|[src/sentriface/components/quality.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/components/quality.py)|N12, N14|Consumer or supporting check|
|[src/sentriface/config.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/config.py)|N12, N14|Consumer or supporting check|
|[src/sentriface/contracts.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/contracts.py)|N12|Cited location|
|[src/sentriface/diagnostics.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/diagnostics.py)|N17|Cited location|
|[src/sentriface/engine.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/engine.py)|N10, N14|Cited location|
|[src/sentriface/integrity.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/integrity.py)|N10, N11|Consumer or supporting check|
|[src/sentriface/licensing/authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/licensing/authority.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/licensing/fingerprint.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/licensing/fingerprint.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/media_registry.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/media_registry.py)|N10, N11|Consumer or supporting check|
|[src/sentriface/model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_activation.py)|N08, N09, N10, N13, N15, N44|Cited location|
|[src/sentriface/model_bundle.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_bundle.py)|N04, N07, N15, N23|Cited location|
|[src/sentriface/model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_errors.py)|N16|Cited location|
|[src/sentriface/model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_provisioning.py)|N22, N23|Cited location|
|[src/sentriface/model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/model_setup.py)|N01, N03, N04, N05, N06, N18, N20, N44|Cited location|
|[src/sentriface/models.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/models.py)|N12, N14|Consumer or supporting check|
|[src/sentriface/offline_guard.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/offline_guard.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/os_network_policy.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/os_network_policy.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/paths.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/paths.py)|N15|Cited location|
|[src/sentriface/recovery.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/recovery.py)|N10, N11|Consumer or supporting check|
|[src/sentriface/release_self_test.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/release_self_test.py)|N30|Cited location|
|[src/sentriface/runtime_hardening.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/runtime_hardening.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/secure_storage.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/secure_storage.py)|N24, N30|Consumer or supporting check|
|[src/sentriface/storage/sqlite_constants.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_constants.py)|N10|Cited location|
|[src/sentriface/storage/sqlite_helpers.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_helpers.py)|N14|Cited location|
|[src/sentriface/storage/sqlite_migrations.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_migrations.py)|N10|Cited location|
|[src/sentriface/storage/sqlite_store.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/storage/sqlite_store.py)|N10|Cited location|
|[src/sentriface/ui.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui.py)|N19|Consumer or supporting check|
|[src/sentriface/ui_static/apple-touch-icon.png](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/apple-touch-icon.png)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/index-CbWS76BG.css](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-CbWS76BG.css)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/index-DoDpX1ty.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/index-DoDpX1ty.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/rolldown-runtime-C_36Fl_j.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/rolldown-runtime-C_36Fl_j.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/vendor-icons-CiF2bI7r.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/vendor-icons-CiF2bI7r.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/vendor-mantine-CYj_narA.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/vendor-mantine-CYj_narA.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/vendor-mantine-DrLRgAFy.css](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/vendor-mantine-DrLRgAFy.css)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/vendor-react-Ba5tqo6q.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/vendor-react-Ba5tqo6q.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/assets/world-hZFPWXo9.js](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/assets/world-hZFPWXo9.js)|N19|Verify generated resource|
|[src/sentriface/ui_static/favicon-32.png](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/favicon-32.png)|N19|Verify generated resource|
|[src/sentriface/ui_static/index.html](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/index.html)|N19|Verify generated resource|
|[src/sentriface/ui_static/sentriface-icon-64.png](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/src/sentriface/ui_static/sentriface-icon-64.png)|N19|Verify generated resource|
|[tests/conftest.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/conftest.py)|N15, N20|Regression or fixture evidence|
|[tests/fixtures/issue114/README.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/README.md)|N11|Regression or fixture evidence|
|[tests/fixtures/issue114/archived-deleted-blocked.sfbackup.enc](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/archived-deleted-blocked.sfbackup.enc)|N11|Regression or fixture evidence|
|[tests/fixtures/issue114/deleted-blocked.sfbackup.enc](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/deleted-blocked.sfbackup.enc)|N11|Regression or fixture evidence|
|[tests/fixtures/issue114/expired-deleted-blocked.sfbackup.enc](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/expired-deleted-blocked.sfbackup.enc)|N11|Regression or fixture evidence|
|[tests/fixtures/issue114/rich-blocked.sfbackup.enc](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/rich-blocked.sfbackup.enc)|N11|Regression or fixture evidence|
|[tests/fixtures/issue114/simple-blocked.sfbackup.enc](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/fixtures/issue114/simple-blocked.sfbackup.enc)|N11|Regression or fixture evidence|
|[tests/qa_coverage.json](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/qa_coverage.json)|N36|Regression or fixture evidence|
|[tests/test_auth_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_auth_api.py)|N01, N02, N03, N16, N17, N18, N19, N42, N36|Regression or fixture evidence|
|[tests/test_backup_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_api.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_backup_crypto.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_crypto.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_backup_service.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_backup_service.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_browser_operator_flows.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_browser_operator_flows.py)|N36|Regression or fixture evidence|
|[tests/test_ci_installer.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_installer.py)|N21, N22, N23, N25, N26, N27, N28, N29, N38, N45|Regression or fixture evidence|
|[tests/test_ci_packaging_acceptance.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_packaging_acceptance.py)|N45, N36|Regression or fixture evidence|
|[tests/test_ci_plan.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_plan.py)|N45, N36|Regression or fixture evidence|
|[tests/test_ci_reuse.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ci_reuse.py)|N45|Regression or fixture evidence|
|[tests/test_cli.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_cli.py)|N44, N47|Regression or fixture evidence|
|[tests/test_engine.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_engine.py)|N12, N13, N14|Regression or fixture evidence|
|[tests/test_init_workflow.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_init_workflow.py)|N10, N11, N12, N13, N14, N46|Regression or fixture evidence|
|[tests/test_installation_fixture.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_fixture.py)|N24, N30, N43|Regression or fixture evidence|
|[tests/test_installation_state.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_installation_state.py)|N07, N08, N09, N15, N24, N30, N43|Regression or fixture evidence|
|[tests/test_issue122_model_errors.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_issue122_model_errors.py)|N36|Regression or fixture evidence|
|[tests/test_linux_source_key_custody.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_linux_source_key_custody.py)|N15, N46|Regression or fixture evidence|
|[tests/test_model_activation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_activation.py)|N04, N05, N06, N07, N08, N09, N10, N11, N15, N46, N47, N36|Regression or fixture evidence|
|[tests/test_model_bundle_authority.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_bundle_authority.py)|N04, N05, N06, N07, N08, N09, N15, N47, N36|Regression or fixture evidence|
|[tests/test_model_onboarding_api.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_onboarding_api.py)|N36|Regression or fixture evidence|
|[tests/test_model_provisioning.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_provisioning.py)|N21, N22, N23, N25, N26, N27, N36|Regression or fixture evidence|
|[tests/test_model_setup.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_model_setup.py)|N36|Regression or fixture evidence|
|[tests/test_offline_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_offline_packaging.py)|N43|Regression or fixture evidence|
|[tests/test_onnx_compatibility.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_onnx_compatibility.py)|N12, N13, N14, N36|Regression or fixture evidence|
|[tests/test_p14_licensing.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_licensing.py)|N24, N30, N33, N34, N35, N43|Regression or fixture evidence|
|[tests/test_p14_packaging.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_p14_packaging.py)|N21, N22, N23, N24, N25, N26, N27, N30, N33, N34, N35, N43, N36|Regression or fixture evidence|
|[tests/test_paths.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_paths.py)|N15, N20|Regression or fixture evidence|
|[tests/test_qa_foundation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_foundation.py)|N20, N36, N44|Regression or fixture evidence|
|[tests/test_qa_journey.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_qa_journey.py)|N20, N36, N44|Regression or fixture evidence|
|[tests/test_queue_regrouping.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_queue_regrouping.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_recognition_lifecycle_filter.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_lifecycle_filter.py)|N12, N13, N14|Regression or fixture evidence|
|[tests/test_recognition_references.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_recognition_references.py)|N10, N11, N12, N13, N14, N46|Regression or fixture evidence|
|[tests/test_release_pipeline.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_pipeline.py)|N21, N22, N23, N25, N26, N27, N28, N29, N31, N32, N33, N34, N35, N37, N38, N39, N40, N41, N45, N36|Regression or fixture evidence|
|[tests/test_release_self_test.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_release_self_test.py)|N24, N28, N29, N30, N38, N43, N45|Regression or fixture evidence|
|[tests/test_research_model_acquisition.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_research_model_acquisition.py)|N21, N22, N23, N25, N26, N27, N36|Regression or fixture evidence|
|[tests/test_source_launcher.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_source_launcher.py)|N15, N46|Regression or fixture evidence|
|[tests/test_storage.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_storage_upgrade_recovery.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_storage_upgrade_recovery.py)|N10, N11, N46|Regression or fixture evidence|
|[tests/test_support_package.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_support_package.py)|N01, N02, N03, N16, N17, N18, N19, N42, N36|Regression or fixture evidence|
|[tests/test_test_isolation.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_test_isolation.py)|N15, N46|Regression or fixture evidence|
|[tests/test_ui.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tests/test_ui.py)|N12, N13, N14, N36|Regression or fixture evidence|
|[tools/dangerous_scripts.md](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tools/dangerous_scripts.md)|N24|Consumer or supporting check|
|[tools/wipe_clean_this_machine_installation_and_data.py](https://github.com/suraj-singh12/sentri-face-edge/blob/41198707d80dd9c66609b264a49402e012b10446/tools/wipe_clean_this_machine_installation_and_data.py)|N24|Consumer or supporting check|

## 18. Staged implementation roadmap

All work below is prospective and conditional on completion of v3.0.0. A hold means the proposed change cannot yet proceed. It says nothing about the release currently in progress. The scope codes refer to section 17.

|Stage and objective|Requires, scope and approach|Exclusions and principal risk|Acceptance and retained evidence|CI and rollback|
|---|---|---|---|---|
|0 · Establish the baseline|Owner confirms qualified main, release commit, tag, tree, manifests and exact installed bytes. Compare changes since this audit, reconcile any dev divergence, synchronize existing dev with qualified main and branch an isolated neutrality effort from dev.|No force updates, lost dev work or retroactive v3 edits. A version delta can mask a different input.|Owner-approved divergence report, ancestry, custody and test-environment record.|Read-only comparison first, no packaging. Stop on drift and retain original refs.|
|1 · Lock invariants|0 → STATE, CAL, SPACE, UP, ENGINE. Capture authorized representative legacy authorities, custom settings, vectors, licences, pending operations and backup cases in a private controlled lab. Characterize alias clients and hardware.|No production upload, dataset acquisition or change to math. Unknown prior lineage is a separate finding.|Golden comparisons and negative cases distinguish old failures from regressions. Preserve non-sensitive summaries only.|Synthetic unit tests plus local private controls. Discard test copies under retention policy.|
|2 · Set rights and retirement boundary|0 → EXTERNAL, LEGAL, DIST, UP. Owner inventories deployed refs, permissions, users, residual media and recovery rights. Secure separate approval for withdrawal and evidence retention.|No deletion or copying by assumption. Dormant installations and old dispatch paths are high risks.|Signed decision per channel, installed-state class, record and grant. Unresolved users retain a supported safe path or transition is held.|Mock authorization checks. Halt changes if service evidence is incomplete. No automatic reopening.|
|3 · Separate new selections from old readers|1 → UI, CAL, STATE. Introduce neutral choice mapping and fresh defaults only. Preserve aliases, hashes and supplied calibration. Characterize malformed graphs and recovery boundaries.|No schema, formula, term or admission tightening in disguise. Old clients may need a paired rollout.|API and CLI contract diffs, legacy round trips, activation and receipt tests, truthful provenance under spoofed names.|Targeted Python tests and synthetic runtime doubles. Revert new selection writer with frontend before release if needed.|
|4 · Align user surfaces|3 plus legal input from 2 → UI, DOC, LOCAL, LEGAL. Update selection, confirmation scope, errors, recovery guidance, fixtures and active docs. Regenerate compiled assets from lock.|Follow AGENTS.md design approval for material changes. No unrelated redesign or destructive edits to notices and evidence. Prevent stale UI/API mixing.|Screens, accessibility tree, status response, role tests, CLI help, reviewed wording, reproducible asset comparison.|Frontend and browser suite, limited API integration. Revert UI, API and generated assets together.|
|5 · Prove release policy|1 and 2 → GUARD, DIST. Add positive policy, independent inventories, input custody and fail-closed two-target verification in isolation.|No weakened gates, no publication or real acquisition for negative tests. Watch self-approved hashes.|Inert negative corpus rejected, sealed policy and verified clean fixture, simulated partial-publication recovery.|Linux policy, planner and fake provider tests. Keep former controls and hold production if policy fails.|
|6 · Retire production path|2, 3 and 5 → DIST, UP, DOC. Disable authorized external entry points first. Remove acquisition and dedicated routing. Atomically update destinations, flags, planners, validators, tests and guides. Remove first-start handling only on continuity proof.|Keep legacy evidence readers and transition safeguards. Avoid a single destructive upgrade for dormant users.|Explicit old-flag refusal, no private dependency, inert stale cache ignored, upgrade and failure-state proof. Document any temporary exception.|Mocked matrix first. Use one consolidated native rehearsal when needed. Fall back to approved BYOM or hold.|
|7 · Qualify neutral product|4–6 → all groups. Freeze dependencies and exact candidate. Run full official acceptance, populated legacy transitions, application regression and manual real-model parity.|No opportunistic tuning, paid infrastructure or unofficial artifact substitution. Omitted real paths block signoff.|Section 19 records, exact hashes, owner and legal approvals, two-target dry reconciliation. Integrate only after decision and renewed head check.|Reuse only eligible exact artifacts and evidence. Run required native gates for final SHA. Keep verified prior installer and paired data recovery plan.|
|8 · Establish replacement safety|Separate approval after 1, before any new-space rollout → SPACE, STATE, ENGINE. Design generation metadata, unknown handling, atomic rebuild and restore compatibility. Include pending and rollback generations.|No forced migration or inference of history. Erased source material may make replacement impossible.|Schema and backup review, interruption tests and proof of no mixed queries. Old same-file operation preserved.|Synthetic incompatible encoders and restore matrix. Revert pointer plus data generation or hold old path.|
|9 · Prototype and compare|Rights to evaluate first, then 7 and isolated B prototypes. Use section 20 with independent disposable galleries. Stage 8 required before any existing-library trials.|No supplier selection, real-library replacement or bundled payload implied. Avoid identity leakage.|Approved rights dossier, reproducible blind report, paired estimates, memory and latency traces, decision record.|Offline benchmark outside general CI. Revert by removing experimental registration and disposing of authorized copies.|
|10 · Optional pack|5, 7–9 plus exact redistribution approval → GUARD, LEGAL, ENGINE, DIST. Verify signed data-only manifest and explicit offline import.|No automatic fallback or second privileged app build. Potential distribution or licence mismatch.|Per-hash grant, notices, independently verified contents, rollback, revocation and exact-candidate approval.|One additional data-pack matrix only if selected. Withdraw future pack availability under owner policy, keep supported lawful installs.|

At the audit read, remote dev was 7e7b4a6434b5dca23afa587d340f4d15e04fcafa, one commit behind main with no dev-only commits. The trees differ substantially. Verify again after v3.0.0. Before relying on the new branch, complete N45. The main CI filters do not name dev. Plan a bounded integration-policy change, approved by the owner through a covered route, with fixture-based event tests. Avoid both silent missing checks and enabling broad feature-branch packaging. Do not reuse a trusted-branch exception on a new branch by renaming it. Reserve narrowly scoped optimization until trust parity is shown.

Parallelize only independent future checks. Use local targeted tests for iterations, aggregate changes before native builds and preserve required branch and release gates. A changed SHA, dependency, recipe, policy or evidence scope demands reevaluation against existing reuse rules. No promise of a fixed build count.


## 19. Regression and acceptance strategy

Build a pre-change oracle using the separately approved qualified revision and control environment. Preserve the software build, provider, dependency versions, hardware, seeds, thread settings, feature flags, input hashes, roles, order and index implementation. Treat embeddings and per-person results as biometric data. Keep them in the approved environment. Publish only permitted summaries and commitments. Simulated engines test workflow plumbing. They cannot prove model quality or parity. Exclude synthetic vectors and isolate all benchmark roots per N46.

|Proof target|Future experiment and pass condition|
|---|---|
|Exact preservation|Before and after upgrade, compare all preexisting sample, proof, pending and recoverable vector BLOBs byte for byte by row identity. Compare original files, usage, calibration, manifest, fingerprints, licence bytes and stable identity fields. Require zero unexplained changes. Compare logical DB rows and key continuity, since encryption randomness and journals can alter container bytes.|
|Numerical equivalence|Same stack and deterministic settings require exact tensor, landmark, crop, embedding, score, tier and order agreement for identical inputs. Collect repeated control/control runs first. Investigate any drift. Across approved nondeterministic stacks pre-register bounded absolute and relative errors per stage from baseline variation plus a cosine error limit. Never use tolerance to accept changed stored bytes. No unexplained changed tier, eligibility, duplicate, owner, top match or committed decision. Resolve ties by existing rules.|
|Real paths|For each authorized legacy combination and generic compatible pair cover small/large images, multiple faces, box fallback, no faces, edge clipping, low quality and near-threshold scores. Freeze gallery snapshots. Exercise linear, optional approximate and fallback paths. Compare queue, lookup, review, reference-only, proof, grouping and search. Compare p50/p95 time, startup and peak memory against pre-approved control variability budgets.|
|Setup|Clean offline start, restricted and permitted roles, arbitrary compatible filenames, misleading names, all bases, consent changes, duplicate and cancel, supplied custom calibration, mismatched hashes, missing fields and neutral defaults. No implicit fallback, advertising, fetch or auto-created entitlement. Confirm fresh candidate still needs authorization.|
|Graph admission|Use benign fixtures for malformed files, incompatible tensor layout, wrong number of outputs, unexpected channels, empty and non-finite vectors and unsupported dependencies. Maintain a set of accepted legacy contracts. Record present validator gaps separately. No new adapter admitted on shapes alone.|
|Authority and interruption|Corrupt each quartet member, swap metadata, test equal-size changes at readiness and full verification, symlink policy, bad previous, expired or replayed tokens, changed active, duplicate operation and failure before/after each durable write. On restart prove authorized state or actionable refusal, consistent receipts and zero unintended fallback.|
|Installation|Exact installer fresh, upgrade, repair, canceled upgrade, downgrade refusal, uninstall/reinstall and legacy transitions on populated licensed data. Multiple users, never-started and interrupted states require explicit continuity evidence. Verify no model rewrite, forced acceptance, new install identity or data loss. Verify locked and unavailable-key cases remain safe.|
|Backup and product|Test supported older and current fixtures, encrypted export, wrong key, damage, nonportable refusal, interrupted restore, same/unknown/different space. Verify media closure, recovery kit, observations, merge/split where supported, correction, relationships, World, filters, searchable collections, evidence, deletion, rights, role-limited views, support redaction and audit history. Confirm original runtime and post-restore search agree.|
|Licence and offline|Use owner-approved test entitlements only. Verify valid, expired, absent, wrong-device and tampered behavior, edition limits, exempt setup boundaries, OS firewall and loopback-only operation. No License Manager or issuer changes. Check repair and uninstall policy lifecycle and evidence of zero unapproved network use.|
|Shipped surfaces|Test the packaged resource set with empty, existing, failed, retry, expired, replaced, rollback and legacy declared status. Compare visible and accessible strings, Help, support, diagnostics, notices and generated release notes. Permit actual provenance and legally required attribution in scope. No preset recommendation, restricted acquisition link or filename hint.|
|Release|Policy tests from section 16 include inert renamed and relocated graphs, nested media, false extensions, colliding paths, extra installed files, unknown overlays, unsigned policy changes and undeclared downloads. Require refusal before staging. Test destination substitution, wrong candidate, missing companion, changed checksum, one-sided publication and resume in service doubles. Verify both complete destinations under separate authorized publication.|

**Sustainable guard.** Fast PR checks inventory references and outbound destinations, imports, network-capable build steps, default writers, selector contracts and CI routing. Require reviewed exceptions by exact path or AST context, purpose, evidence, owner and review date for legacy readers, technical terms, attribution and historical material. Diff normalized text including decoded generated assets and actual API responses. Couple with synthetic negative cases, reproducible frontend comparison and a “no unsigned new model input” policy. Native qualification verifies independent input and output closure. Record the exact result and its digest. A passing keyword filter alone is insufficient.

## 20. Future permissible-model feasibility

No model has been obtained, selected, benchmarked or legally cleared. The published reference sources below describe example implementations at fixed revisions. Validate the actual export, opset, tensor metadata, color/range, postprocessing, external data, CPU operator support and licence chain independently. Never execute supplier-provided Python or dynamic plugins as part of ingestion.

|Candidate|Evidence and engineering assessment|Qualification and cost implications|
|---|---|---|
|OpenCV YuNet detector|[Reference decoder](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_detect.cpp#L138) pads right/bottom to divisibility by 32, uses an image blob and three strides with class, object, box and five-point outputs. It combines clamped class and object scores by square root, decodes offsets and exponential sizes, then suppresses proposals. This differs from the current three-scale two-anchor decoder.|Add detector-specific input, output ordering, confidence, suppression and inverse mapping. Validate point order against legacy alignment. Try fixed versus dynamic inputs and each target image size. Retain same encoder for isolation. Potential CPU benefit is unmeasured. Recheck quality gates, alignment, downstream false matches and calibration.|
|AuraFace v1 recognizer|Treat apparent ArcFace-like support as a hypothesis. No authenticated model-card, graph, licence or training-data evidence packet was established. A 112-square input and 512-value vector, if confirmed, would establish only part of compatibility.|Determine precise transform, RGB/BGR, offset, scaling, template, output node, normalization and distance. Reuse path only after reference parity. Distinct weights imply distinct space even at 512. Test CPU initialization, resident size, session concurrency and gallery accuracy. Review each associated file independently.|
|OpenCV SFace recognizer|[Reference feature extraction](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_recognize.cpp#L54) uses similar five-point 112 geometry and swaps channels with unit scale and no mean. Existing normalization differs. Confirm affine estimation details and output norm. A commonly assumed 128 dimensions remains an unverified hypothesis for a specific export.|Different preprocessing requires an adapter. A non-512 result also needs dimension-aware activation, store, index, queue, backup and migration contracts. No zero padding or truncation. Normalize consistently for the chosen metric and refit thresholds. Compare per-face latency and vector memory on CPU.|
|Other exports|Prioritize demonstrably authorized ONNX exports matching the existing detector or encoder contracts, including alternative lightweight five-point detectors or fixed-length cosine encoders. Architecture names confer no rights. No additional candidate is endorsed.|Prefer existing CPU ONNX Runtime if numerically equivalent. Evaluate OpenCV DNN only against measured need and identical outputs, with native dependencies, resource closure and licence review. Quantized variants require independent hashes, evaluation and permissions.|

OpenCV Zoo [YuNet statement](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/README.md#L67) and [SFace statement](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/README.md#L61) describe MIT and Apache 2.0 respectively for their directories. Verify the exact LFS content, upstream chain, modifications, contributor rights, notices, patent and training-data questions, permitted biometric use, intended commercial and redistribution territories, sublicensing where needed and archival rights. Require explicit no-fee commercial and redistribution evidence before optional distribution. Internal evaluation also needs an appropriate basis. BYOM remains the fallback product decision.

Detector and recognizer development can proceed independently at the protocol level. Pair validation is inherently coupled by geometry and quality. Keeping the encoder does not guarantee equal crops. A different detector need not mandate rewriting history, but a changed crop distribution needs explicit validation. For a float32 gallery with N samples and dimension d, raw vectors need 4Nd bytes before copies and graph overhead. At one million samples, 512 values require about 1.91 GiB and 128 about 0.48 GiB. This does not predict runtime RSS or speed. Include concurrent old and prepared sessions and rollback copies in peak budgets.

### Controlled future benchmark

1. **Pre-register.** Owner selects use cases, tolerable FMR and false positive identification rates, cohort and quality floors, noninferiority margins, CPU/memory budgets and gallery sizes before seeing the held-out results. Include existing lawfully usable baseline only with documented authorization. No reliance on papers for product claims.
2. **Govern data.** Use consented, licensed or otherwise lawfully authorized data with biometric-purpose, evaluation, retention and deletion authority. Minimize access, encrypt, isolate offline, record provenance and remove revoked data. Use audited labels, representative populations and conditions. Include poor light, resolution, compression, yaw/profile, occlusion, age gap and multi-face scenes. Report data gaps without inferring sensitive traits from photos.
3. **Prevent leakage.** Deduplicate files, near-duplicates, bursts and derivatives. Split development, calibration and sealed evaluation by identity and capture group. Within evaluation, separate gallery and genuine probes by session and reserve identities absent from the gallery for impostor probes. Investigate candidate training overlap and document uncertainty. Keep a final untouched confirmation set if selection spans multiple candidates.
4. **Attribute changes.** Score detection independently at predefined IoU thresholds with precision, recall, AP, false detections per image and misses by size. Report normalized landmark error, failure and fallback. Compare recognizers first on identical authorized reference crops, then with their required alignments. Hold encoder fixed for detector comparisons. Finally run each supported pair end to end with the same photo, review and gallery protocol, counting failure to acquire and enroll.
5. **Calibrate separately.** Fit each pipeline's thresholds only on calibration data, freeze thresholds, settings and digests, then measure ROC/DET, FMR, FNMR, true accept rate at target FMR, open-set FPIR/FNIR and detection and identification rate, rank-1/5/k, retrieval recall and ambiguous/duplicate review load. Measure per-person aggregation and repeated media effects, exact versus approximate recall and decision boundary disagreements. Include operating points at current defaults for context without transferring them as justified settings.
6. **Quantify uncertainty.** Use paired probes, predeclared independent impostor sampling, identity/session-cluster confidence intervals and stratified results with denominators. For zero errors in n independent trials a rough 95% upper limit is 3/n. Correlated pairs do not count as independent trials. Mark unsupported rare-event targets inconclusive. Do not tune on failures of the sealed set.
7. **Measure systems performance.** Match CPU class, memory, OS, runtime, threads, power profile, image order, hardware settings and gallery contents. Randomize run order, separate cold startup and warm repeats. Record p50/p95/p99 by decode, detection, alignment, embedding, indexing, grouping, search and full import. Measure faces and photos per second, disk, peak resident memory and restart, rebuild, concurrent activation and restore times across increasing gallery sizes. Report versioned aggregates and anomalies. Select only after both rights and application gates pass.

## 21. Risks and unresolved questions

The most consequential unknowns are private operational status, permission scope, accounts with installer-only media, actual prior qualified bytes, old client dependencies and historical vector lineage. Operationally, startup can fail before setup, runtime readiness is cheaper than full validation and a receipt can be absent after interruption. Quantify these before changing recovery. Verify whether real customers use optional calibration through the API, how restorable records are retained, whether any model history exists outside audited state, which graph variants pass today's permissive checks, which legal texts must ship and which external surfaces remain active. No evidence establishes universal compatibility, a measured false-match rate, safe model interchangeability, the absence of every hidden payload or an actual past rights violation.

## 22. Owner decisions required

* Approve the post-release reference, dev reconciliation, protected compatibility corpus, dev CI routing and Approach A scope. Confirm BYOM as the only default delivery model and a supported client/API transition window.
* Authorize a separate review of live private deployment, grants, historical retention and per-user continuity. Decide whether and when to withdraw new restricted distribution. Resolve dormant installations before authorizing any cleanup.
* Approve prospective notice and terms wording with appropriate legal review, disclosure scope for usage fields, confirmation behavior, calibration recovery and the minimal UI change. Keep licence management independent.
* Decide how to handle unknown or conflicting historical lineage and unsafe replacements. Authorize a separate schema and backup design only if required. Approve evaluation rights, populations, quantitative thresholds and cost constraints before benchmarks. Require a distinct decision for any pack.

## 23. What this audit may still have missed

Machine coverage is universal within the specified Git tree. Semantic review is selective. Indirect imports, dynamic strings, generated workflow values, encoding tricks, audio, unsampled frames, stylized text, individual icon images, embedded database contents, unusual ONNX operators, unregistered caches, subpaths on actual runners, installed telemetry and old forks or tags could change exposure. No actual installer extraction, running UI, API exchange, upgrade, private administrative inspection, validation of real licences, customer media or performance measurement occurred. Live REST metadata can change or omit inaccessible objects. Unseen publication overrides, retained artifacts and external pages require owner inspection. Public history can retain prior acquisition information even after active guidance is removed. No history rewrite is recommended.

### Final completeness gate

|Criterion|Result|
|---|---|
|Commit, tree and every tracked file|Confirmed for the stated snapshot, 712 unique paths. Partial reviews explicitly identified.|
|Seven distinct passes|Completed within the stated read-only scope. Evidence appendix records each pass.|
|Disposition and change impact|47 IDs with A–F codes, rationale, locations, proposed checks and shared impact in section 17. No remediation authorized here.|
|Runtime pathways|Principal startup, admission, use, maintenance, activation, review, rollback and recovery paths traced statically. Exhaustive dynamic equivalence remains unverified.|
|Distribution|Source, planning, publication, installation, upgrade and withdrawal traced. Live private state, settings, cache contents and exact release bytes excluded as recorded.|
|Generated frontend|Tracked resources scanned and compared to existing output. Runtime-fed content separately traced. Exact installed UI unverified.|
|Legacy data, calibration and embeddings|Readers, fingerprints, persistence, matching, index retention and backup limits investigated. Field continuity needs qualification.|
|Attribution and history|Protected by preservation decisions. No legal clearance inferred.|
|External surfaces|Access outcomes and missing evidence recorded separately. No assertion about inaccessible contents.|
|Evidence and questions|Material conclusions tied to source, observed metadata or labeled inference. Known uncertainties recorded above and in the findings.|
|Read-only boundaries|No repository or production modifications, restricted weight acquisition, data collection, supplier contact, additional agents, workflow triggers, release qualification, installer execution, publication or interference with v3.0.0 during this audit.|

## 24. Final recommendation

Authorize the compatibility proof first after release. Preserve the existing engine, local authority and real legal records. Decouple new choices from filenames and provenance, then withdraw dedicated distribution only where rights and continuity are established. Keep dual-public verification and add independent input authorization. Treat new models, migration, performance selection and any future redistribution as separate decisions. The current evidence supports a neutral BYOM direction. It does not authorize an unconditional Research cutover or a replacement model.

