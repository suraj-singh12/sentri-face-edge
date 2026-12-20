# Independent Phase 2 comparison · prospectively specified 20 December 2026

## I0 · Protocol before new inference

Isolated branch `feature/issue-197-independent-trial`, stacked on #209
18e37fe8a7924ea053051deb24cd8881d345ccec. #195 remains at
ec93a0000450244a4503c508d89dc893316d71fc. #177, #197 and #198 are open.
[Previous handoff](VALIDATION.md) and [corrected R2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2)
verified against the live heads and all 13 archived checksums. No new
participant scores accessed. [Frozen inputs](../../qa-evidence/phase2/independent-v1.json)
include every model digest, space, evidence profile and effective trial profile.

The R2 0.80 diagnostic rebound evaluation v1, rebuilt its library and
**separately fit** conservative thresholds. Both calibration and validation
records for that run give .47/.52/.57 and a .21 gap, exactly as for .90.
The diagnostic source profile (3a55225e…) is not the conservative application
profile. #209 encodes the fitted tiers directly into a disposable profile
(e85e4776…) for the .80 space bf3b350b…. Never relabel an existing library.
The .90 space stays fec6404e…. InsightFace keeps its original cuts and no gap.
No fitting, parameter search or adjustment after final access.

### Unit, eligibility and partition

Require documented biometric research permission for this project and
processing environment, local custody, independently reviewed identity, box,
session and capture labels, and documented exclusion of MAPIR participants,
all prior evaluation identities, files and derivatives. No web scraping.
The custodian must check overlaps privately. Distinct dataset names are
insufficient. Use oriented upload-equivalent images and the [M3 screening
contract](VALIDATION.md). Reject hash duplicates and DCT near matches
(including mirrored crops and whole frames), review related files manually.

Partition before scoring. Allocate disjoint people to a calibration dry run
and final validation (target 20/80 by person). Keep all identities from
a group photo together. Use independent capture sessions for enrollment
and probes. Use one frontal and, if available, one oblique GOOD reference
attempt per enrolled person. Keep every failed attempt. Fixed known subjects,
unknown subjects and probes across each split's nested gallery sizes. Include
all known people first and add gallery-only distractors in the custodian's
precommitted order. Aim for 10, 50, 100 and full gallery, omitting impossible
sizes. Full gallery is primary. No relabeling unenrolled knowns as unknowns.
Commit counts, sampling frame and exceptions before any photographic trial.
The private manifest lock binds the exact partition, ordered sources and
machine runtime. No person or image keys in public artifacts.

### Measurement and decision

One process and new encrypted store per engine, split and gallery size on
identical single-thread CPU hardware. Same images, probe order and reference
attempts. Use #209 preprocessing, IoU ≥.50 one-to-one detection, extras,
five unique eligible people ranked by best-reference cosine. Measure all
attempts, successful calls and early exits separately, peak process RSS,
pair distributions and FMR/FNMR per reference, rank 1/5, wrong-person
suggestions, rejection and deferral by capture condition. Count every
known or unknown attempt in FNIR or FPIR respectively. Show scored-only
denominators too. Compare primary Check a photo (Likely), Possible eligibility
before margin and final evaluator separately. Queue eligibility is a proxy
on single probes. Group and draft outcomes can differ. Duplicate ≥.9999
precedes Strong. No automatic association.

Resample connected components of probe identities sharing a capture, keeping
all sessions together, conditional on a fixed gallery. Report cluster counts
and 2,000-draw percentile intervals. Do not use an all-zero bootstrap as
proof of safety. For independent unknowns, a one-sided 95% exact zero-event
bound ≤.001 needs at least 2,995 independent trials. Report independently
sampled index searches separately from clustered all-search rates. If
independence is unverified, withhold the safety conclusion.

Proposed engineering targets, pending owner approval, are detection ≥99%,
FNIR ≤5%, one-sided 95% FPIR upper bound ≤0.1% and mandatory human confirmation.
No commercial adoption, release or redistribution. Baseline authorization
is separate. If infeasible, archive exact blockers and complete independent
engineering checks without substituting fictional results.
