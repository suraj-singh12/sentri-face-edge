"""Local score analysis. No per-probe values or labels leave the process."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from math import floor

import numpy as np

from benchmark import summary
from sentriface.api_server import DUPLICATE_MATCH_SCORE


@dataclass(frozen=True)
class Policy:
    possible: float
    likely: float
    strong: float
    margin: float = 0.0


@dataclass(frozen=True)
class Probe:
    identity: str
    known: bool
    rank: int | None = None
    best: float | None = None
    gap: float | None = None
    negative: float | None = None


def fit(calibration):
    negatives = [p.negative for p in calibration if p.negative is not None]
    gaps = [p.gap for p in calibration if not p.known and p.gap is not None]
    if not negatives or not gaps or not any(p.rank == 1 for p in calibration if p.known):
        raise ValueError("Insufficient calibration comparisons")
    # Strictly above the empirical boundary, even for a score exactly on the grid.
    tail = max(0, floor(max(negatives) * 100) + 1)
    lower = max(0, floor(np.percentile(negatives, 95) * 100) + 1)
    if tail + 15 >= 100:
        raise ValueError("Insufficient headroom for separated tiers")
    policies = {}
    for name, possible, guard, percentile in (
        ("conservative", tail + 5, 10, 95),
        ("balanced", tail, 5, 75),
        ("sensitive", lower, 1, 50),
    ):
        # Confident suggestions always clear the maximum observed negative.
        likely = tail + guard
        margin = (floor(np.percentile(gaps, percentile) * 100) + 1) / 100
        policies[name] = Policy(possible / 100, likely / 100, (likely + 5) / 100, margin)
    return policies


def cluster_interval(errors):
    """Resample probe identities with replacement, conditional on this gallery."""
    rows = np.array([(sum(flags), len(flags)) for flags in errors.values()])
    if len(rows) < 2:
        return None
    rng = np.random.default_rng(177)
    # Preserve the seed and draw order while bounding scratch memory at larger galleries.
    totals = np.empty((2000, 2), dtype=np.int64)
    for start in range(0, len(totals), 50):
        draws = rng.integers(len(rows), size=(50, len(rows)))
        totals[start:start + 50] = rows[draws].sum(axis=1)
    return np.percentile(totals[:, 0] / totals[:, 1], [2.5, 97.5]).round(4).tolist()


def decision(probe, policy):
    """Research disposition. Deferral still counts toward operator workload."""
    if probe.best is None:
        return "unscored"
    if probe.best < policy.possible:
        return "reject"
    if policy.margin > 0 and (probe.gap is None or probe.gap < policy.margin):
        return "defer"
    if probe.best >= DUPLICATE_MATCH_SCORE:
        return "duplicate"
    if probe.best >= policy.strong:
        return "strong"
    return "likely" if probe.best >= policy.likely else "possible"


def evaluate(probes, policy):
    counts = Counter()
    errors = {"fpir": defaultdict(list), "fnir": defaultdict(list)}
    for probe in probes:
        role = "known" if probe.known else "unknown"
        counts[role] += 1
        tier = decision(probe, policy)
        counts[f"{role}_{tier}"] += 1
        suggested = tier not in {"unscored", "reject"}
        ambiguous = tier == "defer"
        accepted = suggested and not ambiguous
        correct = accepted and probe.rank == 1
        counts["review"] += int(suggested)
        counts["ambiguous"] += int(ambiguous)
        counts["wrong_known"] += int(accepted and probe.known and not correct)
        counts["unknown_suggested"] += int(suggested and not probe.known)
        counts["correct"] += int(correct)
        if probe.best is None:
            counts[role + "_failure"] += 1
        if accepted:
            counts[tier] += 1
            counts[tier + "_wrong"] += int(not correct)
        if probe.known:
            errors["fnir"][probe.identity].append(not correct)
        else:
            errors["fpir"][probe.identity].append(accepted)
    result = {"thresholds": asdict(policy), "counts": dict(counts)}
    for metric, groups in errors.items():
        n = sum(map(len, groups.values()))
        failures = sum(map(sum, groups.values()))
        result[metric] = {"errors": failures, "n": n, "rate": failures / n if n else None,
                          "identity_bootstrap_95": cluster_interval(groups)}
    return result


def pair_sweep(genuine, impostor):
    if not genuine or not impostor:
        raise ValueError("Both genuine and impostor scores required")
    rows = []
    for tick in range(-100, 101):
        cutoff = tick / 100
        tp = sum(v >= cutoff for v in genuine)
        fp = sum(v >= cutoff for v in impostor)
        rows.append([cutoff, fp, len(genuine) - tp, round(fp / len(impostor), 6),
                     round(1 - tp / len(genuine), 6), round(tp / len(genuine), 6),
                     round(tp / (tp + fp), 6) if tp + fp else None])
    return {"columns": ["threshold", "false_matches", "false_non_matches", "fmr", "fnmr", "recall", "precision"],
            "rows": rows}


def distribution(values):
    return {**summary(values), "bins_from_minus_one_width_0.05": np.histogram(values, 40, (-1, 1))[0].tolist()}
