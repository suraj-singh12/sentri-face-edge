# CI efficiency, reliability and private-repository readiness

[Tracking issue #169](https://github.com/suraj-singh12/sentri-face-edge/issues/169) records the audit and subsequent owner decisions. The engineering baseline is accepted `dev` at `d6123faa56532c9d4fd705302fc4bdc5e03f9907`. The historical period ends 2026-12-17 01:07:23 UTC.

| Record | Use |
| --- | --- |
| [Baseline](BASELINE.md) | Revisions, actual routing, compute, historical cases and qualification scope |
| [Findings](FINDINGS.md) and [JSON register](findings.json) | Stable IDs, risks, proposed corrections and verification |
| [Roadmap](ROADMAP.md) | Sequencing, estimated savings, prerequisites and effort |
| [Decisions](DECISIONS.md) | Audit decisions and owner choices |
| [Private readiness](PRIVATE-READINESS.md) | Official pricing, governance and reproducible capacity estimates |
| [Evidence](EVIDENCE.md) | Custody, reconciliation and matched before-and-after protocol |
| [Status](STATUS.md) | Verification, outstanding questions and handoff |

The [frozen packet](../../evidence/original/2026-12-17/README.md) contains the [test inventory](../../evidence/original/2026-12-17/test-inventory.csv), the [packaging replay](../../evidence/original/2026-12-17/packaging-replay.csv) and machine-readable historical metrics. Future work should first read the repository’s [contributor guidance](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/AGENTS.md), the [documentation map](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/docs/README.md), and the [model-neutrality workflow](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/docs/model-neutrality/WORKFLOW.md). Preserve the release and owner acceptance controls in the [release process](https://github.com/suraj-singh12/sentri-face-edge/blob/d6123faa56532c9d4fd705302fc4bdc5e03f9907/docs/RELEASE_PROCESS.md).

Linux-first is justified as a staged engineering strategy with an explicit native retention list and conservative defaults. Full formal release qualification and exact Windows installed acceptance stay mandatory. Private GitHub Free at the observed pace and current controls is outside the verified zero-recurring-cost envelope.
