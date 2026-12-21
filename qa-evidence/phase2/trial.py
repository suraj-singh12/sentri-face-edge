"""Fixed gallery plans and aggregate-only statistics for the independent trial."""

import math
from bisect import bisect_right
from collections import defaultdict
from dataclasses import replace

import numpy as np

from operating_points import Policy, cluster_interval, decision, evaluate


def gallery_plan(photos):
    """Only distractors vary. First appearance in the locked inventory breaks ties."""
    gallery = list(dict.fromkeys(f["id"] for p in photos for f in p["faces"] if f["role"] == "gallery"))
    known = {f["id"] for p in photos for f in p["faces"] if f["role"] == "known"}
    if not known or not known.issubset(gallery):
        raise ValueError("Every known probe needs a gallery attempt")
    ordered = [key for key in gallery if key in known] + [key for key in gallery if key not in known]
    return {n: set(ordered[:n]) for n in sorted({10, 50, 100, len(ordered)}) if len(known) <= n <= len(ordered)}


def select_gallery(photos, size):
    plan = gallery_plan(photos)
    size = max(plan) if size is None else size
    if size not in plan:
        raise ValueError("Gallery size is outside the locked plan")
    return [p for p in photos if p["faces"][0]["role"] != "gallery" or p["faces"][0]["id"] in plan[size]]


def components(photos):
    """Use a single resampling unit for each connected set of identities and photos."""
    parent = {}

    def root(key):
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    for photo in photos:
        first, *others = photo["faces"]
        anchor = root(first["id"])
        for other in others:
            parent[root(other["id"])] = anchor
    return {key: root(key) for key in parent}


def upper95(errors, n):
    """One-sided exact binomial bound for independently sampled units only."""
    if not 0 <= errors <= n:
        raise ValueError("Invalid binomial counts")
    if not n:
        return None
    if errors == n:
        return 1.
    if not errors:
        return -math.expm1(math.log(.05) / n)
    k = np.arange(errors + 1)
    log_coeff = np.array([math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                          for i in range(errors + 1)])
    lo, hi = 0., 1.
    for _ in range(52):
        p = (lo + hi) / 2
        cdf = np.exp(log_coeff + k * math.log(p) + (n - k) * math.log1p(-p)).sum()
        if cdf > .05:
            lo = p
        else:
            hi = p
    return hi


def policy_report(probes, policy, clusters, independent=False):
    # Keep raw IDs private. Changing the grouping never changes decision counts.
    grouped = [replace(p, identity=clusters[p.identity]) for p in probes]
    output = evaluate(grouped, policy)
    for metric, known in (("fnir", True), ("fpir", False)):
        row = output[metric]
        row["components"] = len({p.identity for p in grouped if p.known == known})
        interval = row.pop("identity_bootstrap_95")
        row["component_bootstrap_95"] = interval if 0 < row["errors"] < row["n"] else None
    # Prespecify the first unknown search per component in original manifest order.
    # Count acquisition failures here too, exactly as in the all-attempt FPIR.
    index = {}
    for p in grouped:
        if not p.known:
            index.setdefault(p.identity, decision(p, policy) not in {"unscored", "reject", "defer"})
    errors = sum(index.values())
    scored = [p for p in grouped if p.best is not None]
    output["scored_only"] = {
        "fnir": {"errors": output["fnir"]["errors"] - output["counts"].get("known_failure", 0),
                 "n": sum(p.known for p in scored)},
        "fpir": {"errors": output["fpir"]["errors"], "n": sum(not p.known for p in scored)},
    }
    output["index_search_fpir"] = {"errors": errors, "n": len(index),
                                   "upper95": upper95(errors, len(index)) if independent else None}
    return output


def summarize(probes, policy, clusters, independent=False):
    # Check requires Likely, Queue can surface Possible. Neither enforces the research margin.
    check = Policy(policy.likely, policy.likely, policy.strong)
    return {
        "evaluator": policy_report(probes, policy, clusters, independent),
        "possible_without_guard": policy_report(probes, replace(policy, margin=0.), clusters, independent),
        "check_primary": policy_report(probes, check, clusters, independent),
    }


def detection_interval(locations):
    grouped = defaultdict(list)
    for cluster, located in locations:
        grouped[cluster].append(located)
    n = len(locations)
    found = sum(value for _, value in locations)
    return {"n": n, "found": found, "components": len(grouped),
            "component_bootstrap_95": cluster_interval(grouped) if 0 < found < n else None}


class Scores:
    """Fixed-width cosine bins without holding a gallery-sized pair matrix."""

    edges = np.linspace(-1, 1, 41)[1:-1].tolist()

    def __init__(self):
        self.bins = [0] * 40

    def add(self, score):
        if not math.isfinite(score) or abs(score) > 1.000001:
            raise ValueError("Invalid normalized cosine")
        self.bins[bisect_right(self.edges, score)] += 1

    def export(self):
        return {"n": sum(self.bins), "bins_from_minus_one_width_0.05": self.bins}
