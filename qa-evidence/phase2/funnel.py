"""Per-probe failure funnel for validate.py. Standard library only, aggregate output.

Each probe receives exactly one primary stage, assigned in a fixed order:
reference availability, label acquisition, retrieval, then policy outcome.
Overlaps are counted separately so no miss is counted twice. The secondary box
diagnostic never changes the frozen IoU >= .50 acquisition metric.
"""

from collections import Counter

KNOWN_STAGES = ("unavailable_reference", "input_error", "no_box", "box_disagreement", "not_retrieved",
                "below_possible", "deferred", "wrong_person", "correct")
UNKNOWN_STAGES = ("input_error", "no_box", "box_disagreement", "rejected", "deferred", "suggested")
IOU_BINS = 10  # Width .05 from 0 up to the .50 acquisition rule.


def _area(box):
    return max(0, box[2]) * max(0, box[3])


def _intersection(a, b):
    width = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    height = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, width) * max(0, height)


def iou(a, b):
    shared = _intersection(a, b)
    union = _area(a) + _area(b) - shared
    return shared / union if union else 0.0


def contained(detection, label):
    """Secondary rule: the detector box centre lies in the label box and half of it overlaps."""
    cx, cy = detection[0] + detection[2] / 2, detection[1] + detection[3] / 2
    inside = label[0] <= cx <= label[0] + label[2] and label[1] <= cy <= label[1] + label[3]
    return inside and _area(detection) > 0 and _intersection(detection, label) / _area(detection) >= .5


def bands(plan, people):
    """Smallest locked nested gallery containing each enrolled person.

    plan maps gallery size to manifest identities; people maps them to app IDs.
    """
    smallest = {}
    for size in sorted(plan, reverse=True):
        for key in plan[size]:
            if key in people:
                smallest[people[key]] = size
    return smallest


class Funnel:
    def __init__(self, enrolled, band=None):
        self.enrolled = set(enrolled)
        self.band = dict(band or {})
        self.stages = {"known": Counter(), "unknown": Counter()}
        self.box_rule = {"known": Counter(), "unknown": Counter()}
        self.overlap = Counter()
        self.best_unmatched_iou = [0] * IOU_BINS
        self.suggestions = Counter()
        self.pairs = {}
        self.suggested_identities = set()

    def input_error(self, role, truth):
        stage = "input_error"
        if role == "known" and truth not in self.enrolled:
            self.overlap["unavailable_reference_and_input_error"] += 1
            stage = "unavailable_reference"
        self.stages[role][stage] += 1

    def missed(self, role, truth, label, unmatched):
        """A label without an IoU >= .50 box. `unmatched` are the unused detector boxes."""
        best = max((iou(box, label) for box in unmatched), default=0.0)
        self.best_unmatched_iou[min(IOU_BINS - 1, int(best / .05))] += 1
        stage = "box_disagreement" if any(contained(box, label) for box in unmatched) else "no_box"
        if role == "known" and truth not in self.enrolled:
            self.overlap["unavailable_reference_and_" + stage] += 1
            stage = "unavailable_reference"
        self.stages[role][stage] += 1

    def _stage(self, role, truth, rank, tier):
        """tier is the evaluator decision: unscored, reject, defer or an accepted tier."""
        if role != "known":
            return {"unscored": "rejected", "reject": "rejected", "defer": "deferred"}.get(tier, "suggested")
        if truth not in self.enrolled:
            return "unavailable_reference"
        accepted = tier not in ("unscored", "reject", "defer")
        if rank is None:
            return "wrong_person" if accepted else "not_retrieved"
        if not accepted:
            return "deferred" if tier == "defer" else "below_possible"
        return "correct" if rank == 1 else "wrong_person"

    def scored(self, role, truth, rank, tier, probe=None, top=None):
        stage = self._stage(role, truth, rank, tier)
        if stage == "unavailable_reference":
            outcome = tier if tier in ("reject", "defer", "unscored") else "suggested"
            self.overlap["unavailable_reference_and_" + outcome] += 1
        if stage == "suggested":
            self._locate(probe, top)
        self.stages[role][stage] += 1

    def secondary(self, role, truth, rank, tier):
        """Outcome for the unmatched box contained in a missed label. Reported apart."""
        self.box_rule[role][self._stage(role, truth, rank, tier)] += 1

    def _locate(self, probe, top):
        size = self.band.get(top)
        band = "unplaced" if size is None else f"first_in_gallery_{size}"
        self.suggestions[band] += 1
        if probe is not None and top is not None:
            self.pairs.setdefault(band, set()).add((probe, top))
            self.suggested_identities.add(probe)

    def export(self):
        """Counts only. Identity keys never leave this object."""
        known, unknown = self.stages["known"], self.stages["unknown"]
        return {
            "known": {stage: known.get(stage, 0) for stage in KNOWN_STAGES},
            "unknown": {stage: unknown.get(stage, 0) for stage in UNKNOWN_STAGES},
            "overlap": dict(sorted(self.overlap.items())),
            # Secondary analysis of box disagreements only; never added to the primary stages.
            "box_rule_secondary": {
                "known": {stage: self.box_rule["known"].get(stage, 0) for stage in KNOWN_STAGES
                          if stage not in ("input_error", "no_box", "box_disagreement")},
                "unknown": {stage: self.box_rule["unknown"].get(stage, 0) for stage in ("rejected", "deferred",
                                                                                       "suggested")},
            },
            "missed_label_best_unmatched_iou_bins_width_0.05": self.best_unmatched_iou,
            "unknown_suggestions_by_gallery_band": dict(sorted(self.suggestions.items())),
            "unknown_suggestion_identity_pairs_by_band": {band: len(pairs) for band, pairs in sorted(self.pairs.items())},
            "unknown_suggestion_probe_identities": len(self.suggested_identities),
        }
