# Reproduce the M8 comparison

## Reference and application

- Frozen r4 at commit `8bd4c8bcff903d5f40540825d64faa7582e4356a`, path `audit-results/issue-6/2026-11-30-design-final-amendments-r4/prototype`. Obtain the tree through Git, serve that directory on IPv4 loopback, and keep local-storage state fresh for each group.
- Check out the feature candidate named in the acceptance report and follow `AGENTS.md`. Install the committed Python dependencies with `python -m pip install -c requirements-release.lock ".[test,qa,lint]"` in the virtual environment, and run `npm --prefix frontend ci` against the committed lockfile. Rebuild with `npm --prefix frontend run build` and check the generated assets against Git.
- Launch the development runtime with a private keyring session and temporary encrypted data. The Cloud onboarding wrapper, `.venv/bin/sentriface-cloud-session`, initializes a disposable Secret Service and removes the session on exit. On another Linux VM use an equivalent private D-Bus/Secret Service session. The recorder creates and deletes a fresh development data directory per group.
- Python 3.12.14, Playwright 1.65.3, Chromium 156.0.8078.79 and FFmpeg 7.1.5 were used. Node 24.22.3 and npm 11.19.1 built the React assets. Other observed package versions include pytest 9.1.1, sqlcipher3 0.6.2, keyring 25.7.0, NumPy 1.26.4, OpenCV 4.11.0.86 and ONNX Runtime 1.28.0.
- Native Playwright video requires a working FFmpeg in its browser cache. The CDN was blocked in Cloud. A private versioned cache symlink to the installed FFmpeg with libvpx-vp9 was sufficient and verified in a short Playwright recording. On normal networks install Playwright's component with `python -m playwright install ffmpeg`. System FFmpeg with H.264, drawtext and hstack composes the two recordings.

Run the reference server and recorder in separate terminals from the repository root:

```sh
python -m http.server 4173 --bind 127.0.0.1 --directory /path/to/frozen-r4/prototype
```

```sh
export SENTRIFACE_QA_CHROMIUM=/usr/bin/chromium
export PYTHONPATH=tests:.
.venv/bin/sentriface-cloud-session .venv/bin/python -m scripts.m8_record_acceptance world \
  --prototype /path/to/frozen-r4/prototype --output /path/to/evidence
```

Repeat the second command for `people`, `intake-events`, `photo-authority`, `shell-recovery`, `authorization` and `error-recovery`. The output is a pair of independently recorded Chromium views composed as a 2896×948 MP4, with embedded chapters, a chapter JSON file, and selected paired PNGs. The MP4 shows real page transitions. Waits hold each result long enough to read. Timestamps are approximate because the two browser streams start independently.

## Fixture and limits

The app uses the 44 retained fictional identities and 44 Events from the frozen design as comparison data, with explicit note/mention, co-presence and manual-association evidence recorded through the existing development store. The archived People remain present as history; initial Bin and already merged records are represented through canonical fixtures where relevant rather than replaying all historical transitions. Shared photos use synthetic assets, including a deterministic input distinction where the prototype reuses one image for different Events. The fixture selects an approved synthetic profile portrait and sets known favourites. Each imported Event uses its primary prototype photograph, so reference and application may show different photo counts and source-history dates. The actual Cloud clock and reference fixture dates also differ.

Intake recording uses a named synthetic photo with three staged detections. The real application still drives the UI, session, authorization, review, domain operations and persistence. Staged detections and the development embedder exercise workflow and review behavior. Model accuracy, live production activation and Windows-specific gates require the separate native checklist.

For Chromium case coverage use `SENTRIFACE_BROWSER_SMOKE=1`, the Chromium path above, and `pytest -q tests/test_browser_operator_flows.py tests/test_browser_smoke.py` in a private keyring session. For the regular Python suite omit the opt-in variable. Compare the included checksums and check the operation register against case-level evidence before accepting any individual surface.
