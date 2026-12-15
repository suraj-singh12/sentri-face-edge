# #160 · Additional controls and independent comparison checks · 2026-12-15

[PR #161](https://github.com/suraj-singh12/sentri-face-edge/pull/161) · [original measurements](https://github.com/suraj-singh12/sentri-face-edge/tree/f518281c03b1c131bfe7353daeca46f739c54da0/evidence/baseline-v3.0.0/2026-12-15/P1.1) · [matrix](https://github.com/suraj-singh12/sentri-face-edge/blob/24b65923abb3d839e109156edaa16090ebb22666/docs/model-neutrality/ROADMAP.md#comparison-protocol)

## Synthetic source controls · N12, N14, N30, N36, N46, N47

A clean detached 461759dbd62420e599a00ce7f2e028488594ec3f (tree 75d818f32a9e265c3acee9cf4a7af90e287eb5db) used the repository's existing #127 generators, built UI, local API and temporary encrypted libraries. No model sessions, customer data, real photos or installed state. See fixture-hashes.txt, environment.json (last harness write for this series), samples.jsonl (allowlisted measurements, counts, startup and end process records), stats.json (original run hashes and #127 statistics). Do not publish the disposable libraries, authentication material or unfiltered logs.

- oracle.json records 100 identical synthetic outputs with overlapping proposals, confidence filter, decoded box, five ordered landmarks, aligned and fallback crop hashes, tied linear ordering, adjacent binary64 scores on either side of 0.40, 0.50, 0.60 and 0.9999, plus exact boundaries. Presentation and engine decisions differ by design. API possible at 0.40 still gives engine unknown. API likely at 0.50 gives ambiguous. Duplicate at 0.9999 gives strong. No actual ONNX inference, FMR or legacy pair conclusion.
- 294/294 timed #127 sample rows succeeded (14 series of 21 after one warm-up per series). API p50/p95 ms at 250 People 44.075/58.011, at 1,000 People 189.484/240.430. Fresh browser contexts to usable cards 272.3/433.8 and 450.6/620.6. All four historical p95 targets met in this run. Filter, sign-in, detail and Review sessions in stats.json. The harness uses different staging for browser and API. No pairing across those workloads. Linux process memory and in-process server startup are diagnostic only.
- Same host as original controls, with the Cloud Python runtime for the People harness (SQLite 3.51.1, Playwright 1.62.0 rather than historical 1.65.3, Chromium 156, see environment.json). This is a new source observation, not a matched historical comparison. No installed budget derived. World smoke and repeated reads have separate environments and evidence.

Reproduce in Bash in the clean release checkout with E an absolute path outside Git containing these evidence scripts. Use the source control interpreter for oracle.py and the People environment for the remaining commands. The original run used the Cloud Python interpreter with the existing repository test environment's site-packages on PYTHONPATH following src. Keep the same dependency versions. No optimization flags.

```bash
sha256sum -c "$E/fixture-hashes.txt"
PYTHONPATH=src python "$E/oracle.py" > "$E/oracle-repeat.json"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
harness="$PWD/qa-evidence/issue-127-d3d4-acceptance"
for scale in 250 1000; do
  for phase in api people-ui; do
    python "$harness/compare.py" "$phase" --scale "$scale" --expected 461759dbd62420e599a00ce7f2e028488594ec3f --out "$E/people" --scratch "$E/scratch"
  done
done
mkdir "$E/repeat"
# extract.py expects a people subdirectory and writes samples.jsonl locally.
(cd "$E/repeat" && ln -s ../people people && PYTHONPATH="$harness" python ../extract.py > stats.json)
```

## Framework checks

In clean PR source 24b65923abb3d839e109156edaa16090ebb22666 (tree 76cfaf348addd3a5624c880794db33348055e338), run `python -m pytest -q tests/test_phase1_parity.py` (focused.txt, 15 passed) and `python "$E/exercise.py"` (exercise.json with tool SHA-256). Artificial identities and values exercise status handling only. Frozen controls produce NOT RUN, stable example PASS, tail regression FAIL, and mismatched model, revision, incomplete samples and excessive noise BLOCKED. Original audit unchanged. No new finding closure. Await licensed Windows controls, refer to #160.
