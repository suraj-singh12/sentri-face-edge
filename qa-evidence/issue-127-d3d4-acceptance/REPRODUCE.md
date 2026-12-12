# Reproduce the corrective qualification

The companion audit bundle supplies the original fixture generator and measurement utilities at the immutable baseline. The comparison script imports those files unchanged. The application process runs from the clean product worktree supplied to the script. The evidence can live in a separate directory or checkout. See the [baseline instructions](../issue-127-d3d4-qualification/REPRODUCE.md).

Use Python 3.12, the product's locked release dependencies with the test and QA extras, Playwright 1.65.3, PyNaCl 1.6.2, Node and Linux Chromium at `/usr/bin/chromium`. Linux process data uses `/proc`. The run uses the tracked frontend assets, an in-memory test key vault, disposable synthetic data and loopback HTTP.

Run these commands from the corresponding clean measured product checkouts. Set `bundle` to the absolute path of this evidence folder and `scratch` to a new writable results location outside that worktree. `AUDIT_PY` can point to a disposable virtual environment's Python executable.

```sh
preliminary=76e5834b1c06c019f5f3c6fd00a459151344949d
# Run from this checkout for API, payload, archive and breadth evidence.
bash "$bundle/run.sh" "$scratch/preliminary" "$preliminary"

final=841e6a76e9f35c69849379e29f0d3ab992f79a4a
# Run from this checkout for the final focus, People UI and reliability matrix.
bash "$bundle/final-run.sh" "$scratch/after" "$final"
```

The preliminary run is retained with its 620 px focus interruption. The final run uses the corrected compact proof drawer. The two revisions have byte-identical Python source. The final run repeats the full UI acceptance ladder and the concurrency, interaction and stability probes.

The run checks the exact commit, records the tree and frontend asset hashes, and refuses any source worktree with uncommitted files. It runs phases sequentially. Individual failures remain in the ledger and later independent phases can finish. Timed-out workers have a limited grace period before the disposable result root is cleaned up.

The matched baseline metrics come from the frozen audit raw rows. The fresh baseline anchor below repeats the complete payload fingerprint tests with the same synthetic distributions and authorization checks. Run it from the clean pinned baseline using the same evidence folder.

```sh
baseline=82a044b1484bfdbde4b663ccf30fe83f218ba3e7
python "$bundle/compare.py" payload --expected "$baseline" --out "$scratch/before" --scratch "$scratch/fixtures"
```

The People timing phases run 21 measured requests or cold browser contexts per lower tier and use a bounded sample at the larger tiers. The extra 5,000-People phase adds enough secondary API trials for the proposed tails. Browser phases separately test first visible People cards, the Events Participant picker and Review draft readiness. The World phase checks 50 keyboard trials of each condition at 1,440, 620 and 390 pixels. It delays a genuine Event response, moves keyboard focus in the failure control, and requires a replacement proof node in the revised-graph condition.

Regenerate the machine-readable summary and report from the retained JSONL using the published evidence folder from the product PR. Use Matplotlib for the optional scaling figure. The original audit CSV files retain their original line endings and checksums.

```sh
python "$bundle/analyze.py" "$bundle/../issue-127-d3d4-qualification/raw" \
    "$bundle/raw/before" "$bundle/raw/after" "$bundle/raw/preliminary" "$bundle/summary.json"
python "$bundle/report.py" "$bundle"
python "$bundle/plot.py" "$bundle/summary.json" "$bundle/scaling.png"
python "$bundle/validate.py" "$bundle"
(cd "$bundle" && sha256sum --check SHA256SUMS)
```
