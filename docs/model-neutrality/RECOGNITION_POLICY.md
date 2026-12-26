# Phase 2 recognition-policy decision package · 26 December 2026

**Status: proposal for owner decision. Nothing here is implemented.** Research
branch `feature/issue-200-hosted-qualification`, issues #198 and #218 under #177.
The frozen values stay unchanged: Possible 0.47, Likely 0.52, Strong 0.57,
evaluator gap 0.21 and YuNet detector arms 0.90 and 0.80. Any experiment with
these choices must run as a separately labelled exploratory arm and must never
reuse the held-out validation split that decides adoption.

## Words used here

- **Score**: cosine similarity between a face and a person's best saved reference.
- **Primary suggestion**: the single named person the app puts forward for one-click confirmation.
- **Possible match**: a candidate listed for the operator to inspect, without a one-click accept.
- **Gap**: the top person's score minus the next *different* person's score.
- **Application**: what SentriFace shows today. **Evaluator**: the benchmark rule in
  `qa-evidence/phase2/validate.py` that produced the historical numbers.

## What the application does today

Verified on synthetic controls in hosted run
[51850217561](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850217561)
(P2Q-15) and in #209 (26 parity cases):

| Situation | Check a photo | Encounter review Queue | Evaluator (benchmark only) |
|---|---|---|---|
| Top score below 0.47 | Listed as a weaker alternative for browsing | No accept action | Rejected |
| 0.47 to below 0.52 | Possible match only | One-click accept offered | Suggested only if gap ≥ 0.21 |
| 0.52 or more, clear gap | Primary suggestion | Accept offered | Suggested |
| 0.52 or more, no second person (one-person gallery) | Primary suggestion | Accept offered | Deferred to review |
| Two people tied at 0.57 | Primary suggestion | Accept offered | Deferred to review |
| Duplicate 0.9999 with another person at 0.91 | Primary (duplicate notice) | Accept offered | Deferred, then labelled duplicate |
| Any suggestion | Operator must confirm, correct or cancel | Same | Not applicable |

Reference Only enrollment confirms a WARN-quality face as GOOD (and the screen calls
it "good quality", #221). It offers Proof Only or explicit Accept poor quality for
BAD faces. The benchmark enrolls GOOD faces only (P2Q-01, P2Q-18).

## What the historical photographs show

Candidate YuNet 0.90 + AuraFace, tier-derived from archived Windows scores
([I8 table](INDEPENDENT.md#i8--qualification-follow-up-21-december-2026)).
These cohorts are exploratory: custody, labels and prior-subject exclusion are
unverified (#211). Read them as direction, not proof.

| Run | Evaluator (gap 0.21) correct · false · deferred | Queue proxy (Possible, no gap) | Check primary (Likely, no gap) |
|---|---|---|---|
| MUCT validation, 97 people | 249 · 6 · 6 | 249 · 12 · 0 | 249 · 6 · 0 |
| MUCT calibration, 47 people | 51 · 0 · 2 | 51 · 2 · 0 | 51 · 1 · 0 |
| PICS validation, 77 people (quarantined) | 129 · 11 · 2 | 130 · 12 · 0 | 127 · 10 · 0 |

- Accepting at Possible without a gap is the leakiest rule: on MUCT it doubled false
  suggestions (12 against 6) and gained no correct ones.
- Check's Likely cut already removed the same false suggestions as the gap on MUCT
  validation. The gap added protection on MUCT calibration (1 false suggestion).
  It deferred no score of 0.52 or more on any validation row. Its only cost was one
  correct PICS search in the Possible band (I10, P2Q-11, P2Q-13).
- All six MUCT false suggestions came from one identical-twin pair, scored Strong and
  cleared every rule. **No threshold separated the twins.**
- On PICS 77 people, 237 of 379 matched searches had a best score below 0.47.
  Of the 65 known people among them, only 9 had the right person on top. Weak lists
  are mostly noise.
- Twelve of 77 PICS people had no usable reference because the benchmark rejected
  WARN and BAD faces on video stills. The app would have accepted the WARN ones.

## Recommendation

| Topic | Recommended policy | Main alternative | Trade-off in plain words |
|---|---|---|---|
| Human confirmation | Keep mandatory for every suggestion, including Strong and duplicates | None recommended | Twins scored Strong; only a person with context can catch them |
| Possible matches (0.47–0.52) | Show as a list to inspect; **no one-click accept in Queue** (align Queue with Check) | Keep Queue accepting at 0.47 | On MUCT this removes 6 of 12 false one-click suggestions and loses no correct one. On PICS it removes 2 false and moves 3 correct ones into the inspect list. Operators click once more for borderline faces |
| Primary suggestion | Only at 0.52 or more **and** the next different person at least 0.21 lower | Today's Check (0.52, no gap) | The gap deferred no validation score of 0.52 or more and caught 1 calibration false suggestion. Tied or close people are shown side by side instead |
| Ties and close runners-up | No primary; show both people as Possible matches | Pick the higher score | Prevents choosing between near-equal people by a rounding difference |
| One-person gallery | Primary only at Strong (0.57); 0.47–0.57 shown as Possible match | Today's app (primary at 0.52); or evaluator (always defer) | Always deferring makes a one-person library useless; the middle rule keeps a margin when there is nobody to compare against. No photographic measurement exists for this case |
| Duplicate candidates (≥ 0.9999) | Show a duplicate notice; if another person is within the gap, show a conflict for review, not an accept | Today's primary duplicate | Same photo saved under two people is a data problem, not a match |
| Weaker alternatives (< 0.47) | Hide by default; offer explicit "Search all people" browsing | Keep listing them | PICS shows these lists rarely contain the right person |
| WARN references | Keep accepting with the operator's choice, relabel as "usable with warnings" (#221) and record the reason | Benchmark-style GOOD only | GOOD-only lost 12 of 77 PICS people; relabelling keeps operators informed without blocking enrollment |
| Twins and close lookalikes | Confirmation plus operator guidance to add distinguishing references; evaluate with a twins cohort (ND-TWINS, see [readiness](PHOTOGRAPHIC_READINESS.md#m3--dataset-acquisition-shortlist)) | Higher thresholds | Higher cuts would lose genuine matches and still not separate twins |

Keep the evaluator unchanged so historical and future numbers stay comparable.
If the owner adopts any row, implement it as a separate, approved product issue
with its own tests. Measure it on a calibration split or a separately registered
exploratory cohort first, then confirm once on fresh held-out validation.

## Owner decisions needed

1. Accept or amend each row above (#198).
2. Approve or amend the proposed targets: detection ≥ 99%, FNIR ≤ 5%, one-sided 95%
   FPIR upper bound ≤ 0.1%, mandatory confirmation (#197).
3. Decide whether WARN references count as enrolled in the next benchmark, as a
   second exploratory arm only (#218).
