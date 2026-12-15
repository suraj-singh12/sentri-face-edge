"""Plot the matched mixed-library People measurements and timeout bounds."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

from analyze import SCALES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.summary.read_text())
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained", sharey=True)
    figure.suptitle("SentriFace Edge: mixed-library People responsiveness", fontsize=15)
    for axis, (case, title, bound, targets) in zip(axes, (
        ("people-full", "Full collection API", 60000, (500, 1200)),
        ("people-first", "First usable cards", 35000, (750, 1500)),
    )):
        for revision, label, color in (
            ("baseline", "Baseline median", "#84644e"),
            ("candidate", "Candidate median", "#075d71"),
        ):
            values = [data[str(scale)][case][revision] for scale in SCALES]
            points = [(scale, item["p50"]) for scale, item in zip(SCALES, values) if "p50" in item]
            axis.plot(*zip(*points), marker="o", color=color, label=label)
            for scale, item in zip(SCALES, values):
                if item.get("failed") and not item.get("successful"):
                    axis.scatter(scale, bound, marker="^", facecolors="none", edgecolors=color)
                    axis.annotate(f">{bound / 1000:g} s", (scale, bound), xytext=(0, 9),
                                  textcoords="offset points", ha="center", color=color)
        axis.scatter(SCALES[:2], targets, marker="_", s=150, color="#a23a4a", label="p95 target")
        axis.scatter(SCALES[:2], [data[str(scale)][case]["candidate"]["p95"] for scale in SCALES[:2]],
                     facecolors="none", edgecolors="#075d71", label="Candidate p95")
        axis.set(title=title, xlabel="People, logarithmic scale", xscale="log", yscale="log", ylim=(18, 130000))
        axis.set_xticks(SCALES, [f"{n:,}" for n in SCALES])
        axis.grid(axis="y", alpha=.3)
    axes[0].set_ylabel("Milliseconds, logarithmic scale")
    axes[0].legend(loc="upper left")
    figure.savefig(args.output, dpi=180)


if __name__ == "__main__":
    main()
