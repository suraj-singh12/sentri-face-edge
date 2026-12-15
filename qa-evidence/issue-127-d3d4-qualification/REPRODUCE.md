# Reproduce the D3–D4 qualification

Product commit `82a044b1484bfdbde4b663ccf30fe83f218ba3e7`, tree `b256684d9111113cd2f847e29c67ab3117d877f0`. The prior fixture, SQL and browser utilities come from #125 at `8f3e97bf46df5a7d728a1c6af0e2faf6da750875`.

Use a disposable clone and a clean detached worktree for the product. `harness` is the absolute path to this package. `scratch` is a new directory outside the source worktree. This package includes the four unchanged prior utilities. The `git archive` command below also retrieves them from their original revision if needed.

```sh
git fetch origin 82a044b1484bfdbde4b663ccf30fe83f218ba3e7
git fetch origin 8f3e97bf46df5a7d728a1c6af0e2faf6da750875
git archive 8f3e97bf46df5a7d728a1c6af0e2faf6da750875 \
    qa-evidence/issue-125-performance/audit.py \
    qa-evidence/issue-125-performance/extra.py \
    qa-evidence/issue-125-performance/profiling.py \
    qa-evidence/issue-125-performance/recheck/run.py | tar -xf - -C "$harness"
git worktree add --detach "$scratch/product" 82a044b1484bfdbde4b663ccf30fe83f218ba3e7
cd "$scratch/product"
python3.12 -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install -c requirements-release.lock '.[test,qa]' 'playwright==1.65.3' 'PyNaCl==1.6.2'
AUDIT_PY="$scratch/venv/bin/python" bash "$harness/reproduce.sh" "$scratch/result"
```

The runner expects a compatible Chromium executable at `/usr/bin/chromium`, ordinary Linux `/proc` and cgroup-v2 counters, and Node for the environment manifest. It uses the committed frontend assets. The dependencies are installed into the disposable environment and the production worktree stays clean. The fixture keyring is in memory. The server uses dev mode, signed-in authorization, SQLCipher, protected generated images and OS-assigned loopback ports. Face inference and matching are outside the timed workload.

The fixtures preserve their generated distributions, pixel seed and input sizes. SQLite salts, operation UUIDs and timestamps produced by the product can vary. The OS manages filesystem caches. Run phases sequentially. The full-list API stress requests get one attempt with a 60-second timeout. The cold People UI stress requests get one attempt with a 35-second usable-content budget. Keep partial results and timeouts. The wrapper removes each disposable root after the child process exits.

The original raw directory includes collector pilots. The initial 250-People Explore API request omitted the required evidence filter and returned HTTP 400. The corrected samples are in `world-route.jsonl`. The initial profile locator matched two headings, and the initial review locator could select the retained-media batch. The revised focused runs use the profile hero heading and the draft's progress-bearing row. A 5,000-record collector pilot removed its disposable root while a timed-out server thread was still reading. Its successful and timed-out samples precede teardown and remain in the ledger. The reproduction wrapper waits for process exit before deleting the scratch root. These collector corrections leave the product unchanged.

`summarize.py` excludes warm-ups from sample statistics. The nearest-rank p95 is reported with at least 20 successful trials. Smaller samples show individual values in the raw JSONL and medians/maxima in the summary tables. To regenerate the supplied evidence table and optional plot from the bundled raw rows, use `python summarize.py raw regenerated --original-pilots --plot`. Use a Python environment with Matplotlib and a writable `MPLCONFIGDIR` for `--plot`. Omit `--original-pilots` for a new campaign. Use `python render-report.py raw regenerated regenerated/REPORT.md --ci success` to rebuild the report from this campaign. The `success` flag records the already-verified hosted result for this baseline.
